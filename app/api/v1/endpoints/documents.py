import asyncio
import hashlib
import logging
import math
import os
import zipfile
import io
import time
import re
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Request, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.security import get_current_user
from app.schemas.api_models import UploadResponse
from app.db.session import get_db, SessionLocal
from app.db.models import DocumentRecord, DocStatus, utc_now
from app.core.rate_limit import limiter
from app.core.supabase_client import supabase_client

logger = logging.getLogger("AMALDA_API")
router = APIRouter()

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024          # 10 MB upload cap
MAX_OPENXML_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MB zip-bomb cap
READ_CHUNK_BYTES = 256 * 1024                   # 256 KB streaming read chunk

SUPPORTED_FORMATS_LABEL = "PDF, DOCX, XLSX, PPTX, TXT, CSV, PNG, JPG, TIFF, or WEBP"

EXT_MIME_MAP = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".csv": "text/plain",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".webp": "image/webp",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}

OPENXML_REQUIRED_MEMBER = {
    ".docx": "word/document.xml",
    ".xlsx": "xl/workbook.xml",
    ".pptx": "ppt/presentation.xml",
}


def secure_filename(filename: Optional[str]) -> str:
    if not filename:
        return ""
    base = os.path.basename(filename)
    cleaned = re.sub(r"[^A-Za-z0-9_.-]", "_", base).strip(" .")
    return cleaned or "unnamed_file"


def resolve_mime_from_filename(filename: str) -> str:
    ext = os.path.splitext(filename.lower())[1]
    return EXT_MIME_MAP.get(ext, "application/octet-stream")


def _looks_like_plain_text(file_bytes: bytes) -> bool:
    sample = file_bytes[:8192]
    if not sample:
        return False

    # Reject disguised binary headers
    if (
        sample.startswith(b"%PDF-")
        or sample.startswith(b"\x89PNG\r\n\x1a\n")
        or sample.startswith(b"\xff\xd8\xff")
        or sample.startswith(b"PK\x03\x04")
        or sample.startswith(b"MZ")
        or sample.startswith(b"\x7fELF")
    ):
        return False

    # Allow UTF-16 with BOM
    if sample.startswith((b"\xff\xfe", b"\xfe\xff")):
        return True

    # Reject NUL bytes (binary content)
    if b"\x00" in sample:
        return False

    control_bytes = sum(1 for b in sample if b < 9 or (13 < b < 32))
    return (control_bytes / len(sample)) < 0.05


def validate_and_resolve_mime(file_bytes: bytes, safe_name: str) -> str:
    """
    Strict defense-in-depth file validation:
    1. Rejects empty files.
    2. Enforces strict extension allowlist (blocks .zip, .html, .js, .exe, .doc, etc.).
    3. Verifies actual magic-byte file signature matches the declared extension.
    4. Validates OpenXML internal structure & enforces zip-bomb uncompressed size cap.
    """
    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="This file is empty. Please upload a document with readable content.",
        )

    ext = os.path.splitext(safe_name.lower())[1]
    if ext not in EXT_MIME_MAP:
        raise HTTPException(
            status_code=415,
            detail=f"This file format is not supported. Please upload a {SUPPORTED_FORMATS_LABEL} file.",
        )

    header = file_bytes[:16]

    if ext == ".pdf":
        if not header.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=415,
                detail="Invalid PDF file. Please upload a valid PDF document.",
            )
        return "application/pdf"

    if ext == ".png":
        if not header.startswith(b"\x89PNG\r\n\x1a\n"):
            raise HTTPException(
                status_code=415,
                detail="Invalid PNG image. Please upload a valid PNG file.",
            )
        return "image/png"

    if ext in (".jpg", ".jpeg"):
        if not header.startswith(b"\xff\xd8\xff"):
            raise HTTPException(
                status_code=415,
                detail="Invalid JPEG image. Please upload a valid JPG or JPEG file.",
            )
        return "image/jpeg"

    if ext in (".tif", ".tiff"):
        if not (header.startswith(b"II*\x00") or header.startswith(b"MM\x00*")):
            raise HTTPException(
                status_code=415,
                detail="Invalid TIFF image. Please upload a valid TIFF file.",
            )
        return "image/tiff"

    if ext == ".webp":
        if not (header.startswith(b"RIFF") and len(header) >= 12 and header[8:12] == b"WEBP"):
            raise HTTPException(
                status_code=415,
                detail="Invalid WEBP image. Please upload a valid WEBP file.",
            )
        return "image/webp"

    if ext in OPENXML_REQUIRED_MEMBER:
        if not header.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=415,
                detail=f"Invalid {ext.upper()} file. Please upload a valid Office document.",
            )
        required_member = OPENXML_REQUIRED_MEMBER[ext]
        try:
            with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
                infos = zf.infolist()
                total_uncompressed = sum(info.file_size for info in infos)
                if total_uncompressed > MAX_OPENXML_UNCOMPRESSED_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail="Document uncompressed content exceeds safety limits.",
                    )
                namelist = {info.filename for info in infos}
                if required_member not in namelist:
                    raise HTTPException(
                        status_code=415,
                        detail=f"This file is not a valid {ext.upper()} document. Please upload a {SUPPORTED_FORMATS_LABEL} file.",
                    )
        except HTTPException:
            raise
        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=415,
                detail=f"Corrupted {ext.upper()} file. Please re-save and upload again.",
            )
        return EXT_MIME_MAP[ext]

    if ext in (".txt", ".csv"):
        if not _looks_like_plain_text(file_bytes):
            raise HTTPException(
                status_code=415,
                detail="This text file contains unsupported binary data. Please upload a valid UTF-8 text or CSV document.",
            )
        return "text/plain"

    raise HTTPException(
        status_code=415,
        detail=f"This file format is not supported. Please upload a {SUPPORTED_FORMATS_LABEL} file.",
    )


async def _read_upload_bounded(file: UploadFile, max_bytes: int) -> bytes:
    """Streams UploadFile in bounded chunks to prevent OOM on oversized uploads."""
    buf = bytearray()
    while True:
        chunk = await file.read(READ_CHUNK_BYTES)
        if not chunk:
            break
        buf.extend(chunk)
        if len(buf) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail="File is too large. Maximum allowed size is 10 MB.",
            )
    return bytes(buf)


@router.get("/")
def list_documents(
    status_filter: Optional[str] = Query(
        None,
        description="Filter by status: ALL, COMPLETED, PROCESSING (or ACTIVE), FAILED",
    ),
    search: Optional[str] = Query(None, description="Case-insensitive filename search"),
    page: Optional[int] = Query(None, ge=1, description="1-based page number"),
    page_size: Optional[int] = Query(None, ge=1, le=100, description="Items per page"),
    skip: int = Query(0, ge=0, description="Legacy offset (used if page is not provided)"),
    limit: int = Query(100, ge=1, le=200, description="Legacy limit (used if page_size is not provided)"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user["user_id"]
    try:
        actual_files_in_bucket = supabase_client.list_files(user_id=user_id)

        base_query = db.query(DocumentRecord).filter(
            DocumentRecord.user_id == user_id,
            DocumentRecord.deleted_at == None,
        )
        if actual_files_in_bucket:
            base_query = base_query.filter(DocumentRecord.filename.in_(actual_files_in_bucket))

        processing_statuses = [DocStatus.PROCESSING, DocStatus.PENDING]
        if hasattr(DocStatus, "QUEUED"):
            processing_statuses.append(getattr(DocStatus, "QUEUED"))

        all_count = base_query.count()
        completed_count = base_query.filter(DocumentRecord.status == DocStatus.COMPLETED).count()
        processing_count = base_query.filter(DocumentRecord.status.in_(processing_statuses)).count()
        failed_count = base_query.filter(DocumentRecord.status == DocStatus.FAILED).count()

        filtered_query = base_query
        if search and search.strip():
            filtered_query = filtered_query.filter(
                DocumentRecord.filename.ilike(f"%{search.strip()}%")
            )

        normalized_status = (status_filter or "").strip().upper()
        if normalized_status and normalized_status != "ALL":
            if normalized_status == "COMPLETED":
                filtered_query = filtered_query.filter(DocumentRecord.status == DocStatus.COMPLETED)
            elif normalized_status in ("PROCESSING", "ACTIVE", "PENDING", "QUEUED"):
                filtered_query = filtered_query.filter(
                    DocumentRecord.status.in_(processing_statuses)
                )
            elif normalized_status == "FAILED":
                filtered_query = filtered_query.filter(DocumentRecord.status == DocStatus.FAILED)

        total_filtered = filtered_query.count()

        effective_page_size = page_size if page_size is not None else limit
        total_pages = max(1, math.ceil(total_filtered / effective_page_size)) if effective_page_size else 1

        if page is not None:
            effective_page = min(page, total_pages)
            effective_skip = (effective_page - 1) * effective_page_size
        else:
            effective_skip = skip
            effective_page = (effective_skip // effective_page_size) + 1 if effective_page_size else 1

        db_records = (
            filtered_query
            .order_by(DocumentRecord.created_at.desc())
            .offset(effective_skip)
            .limit(effective_page_size)
            .all()
        )

        validated_documents = [
            {
                "filename": r.filename,
                "status": r.status.value if r.status else None,
                "created_at": r.created_at,
                "error": r.error_message,
            }
            for r in db_records
        ]

        return {
            "total": total_filtered,
            "total_records": total_filtered,
            "page": effective_page,
            "page_size": effective_page_size,
            "total_pages": total_pages,
            "has_next": effective_page < total_pages,
            "has_prev": effective_page > 1,
            "skip": effective_skip,
            "limit": effective_page_size,
            "counts": {
                "all": all_count,
                "completed": completed_count,
                "processing": processing_count,
                "failed": failed_count,
            },
            "documents": validated_documents,
        }
    except Exception as e:
        logger.error(f"Failed to list documents: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Unable to load documents right now.")


@router.get("/{filename}/status")
def get_document_status(
    filename: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user["user_id"]
    safe_name = secure_filename(filename)
    record = db.query(DocumentRecord).filter(
        DocumentRecord.user_id == user_id,
        DocumentRecord.filename == safe_name,
        DocumentRecord.deleted_at == None,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    job_status = supabase_client.get_job_status(safe_name)
    return {
        "filename": record.filename,
        "status": record.status.value if record.status else None,
        "error_message": record.error_message,
        "total_pages": job_status["total_pages"] if job_status else 1,
        "processed_pages": job_status["processed_pages"] if job_status else 0,
        "is_ready": record.status == DocStatus.COMPLETED,
    }


@router.get("/{filename}/chunks")
def get_document_chunks(
    filename: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user["user_id"]
    safe_name = secure_filename(filename)
    record = db.query(DocumentRecord).filter(
        DocumentRecord.user_id == user_id,
        DocumentRecord.filename == safe_name,
        DocumentRecord.deleted_at == None,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found or deleted.")
    try:
        vector_db = request.app.state.db
        chunks = vector_db.get_chunks_by_filename(safe_name, user_id=user_id)
        if not chunks:
            raise HTTPException(status_code=404, detail="No chunks found for this document in vector store.")
        return {"filename": safe_name, "total_chunks": len(chunks), "chunks": chunks}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch chunks for {safe_name}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Unable to load document text.")


@router.delete("/{filename}")
def delete_document(
    filename: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user["user_id"]
    safe_name = secure_filename(filename)
    try:
        record = db.query(DocumentRecord).filter(
            DocumentRecord.user_id == user_id,
            DocumentRecord.filename == safe_name,
        ).first()
        if not record:
            raise HTTPException(status_code=404, detail="Document not found.")

        record.deleted_at = utc_now()
        db.commit()

        vector_db = request.app.state.db
        purged_count = vector_db.delete_document_embeddings(safe_name, user_id=user_id)
        supabase_client.delete_file(safe_name, user_id=user_id)

        logger.info(f"Successfully soft-deleted document '{safe_name}' for user '{user_id}'.")
        return {
            "status": "success",
            "filename": safe_name,
            "embeddings_purged": purged_count,
            "message": f"Document '{safe_name}' deleted.",
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete document {safe_name}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Unable to delete document right now.")


@router.get("/{filename}/download")
def download_document(
    filename: str,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["user_id"]
    safe_name = secure_filename(filename)
    try:
        file_bytes = supabase_client.get_file_bytes(safe_name, user_id=user_id)
        media_type = resolve_mime_from_filename(safe_name)
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=media_type,
            headers={
                "Content-Disposition": f'inline; filename="{safe_name}"',
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, no-store",
            },
        )
    except Exception as e:
        logger.error(f"Failed to stream document {safe_name} for user {user_id}: {e}")
        raise HTTPException(status_code=404, detail="Document file not found.")


def _persist_uploaded_document(
    user_id: str, safe_filename: str, file_bytes: bytes, mime_type: str
) -> UploadResponse:
    raw_hash = hashlib.sha256(file_bytes).hexdigest()
    unique_file_hash = f"{user_id}_{raw_hash}_{int(time.time())}"

    supabase_client.save_file_bytes(
        safe_filename, file_bytes, content_type=mime_type, user_id=user_id
    )

    db = SessionLocal()
    try:
        existing_doc = db.query(DocumentRecord).filter(
            DocumentRecord.user_id == user_id,
            DocumentRecord.filename == safe_filename,
        ).first()

        if existing_doc:
            if existing_doc.deleted_at is None and existing_doc.status in [
                DocStatus.COMPLETED, DocStatus.PROCESSING, DocStatus.PENDING
            ]:
                return UploadResponse(
                    filename=safe_filename,
                    message=f"Document already exists (Status: {existing_doc.status.value if existing_doc.status else 'UNKNOWN'}).",
                )
            existing_doc.deleted_at = None
            existing_doc.status = DocStatus.PENDING
            existing_doc.file_hash = unique_file_hash
            existing_doc.error_message = None
            db.commit()
        else:
            new_doc = DocumentRecord(
                user_id=user_id,
                filename=safe_filename,
                file_hash=unique_file_hash,
                status=DocStatus.PENDING,
            )
            db.add(new_doc)
            db.commit()

        return UploadResponse(filename=safe_filename, message="Upload complete! Document is now processing.")
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Database Integrity Error during upload: {e}")
        raise HTTPException(
            status_code=500,
            detail="A document with this name could not be saved. Please rename the file and try again.",
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Upload Crash: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Unable to process upload right now. Please try again.")
    finally:
        db.close()


@router.post("/upload", response_model=UploadResponse)
@limiter.limit("10/minute")
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["user_id"]
    safe_name = secure_filename(file.filename)

    if not safe_name or safe_name == "unnamed_file":
        raise HTTPException(status_code=400, detail="Invalid filename.")

    file_bytes = await _read_upload_bounded(file, MAX_FILE_SIZE_BYTES)
    mime_type = validate_and_resolve_mime(file_bytes, safe_name)

    return await asyncio.to_thread(_persist_uploaded_document, user_id, safe_name, file_bytes, mime_type)
