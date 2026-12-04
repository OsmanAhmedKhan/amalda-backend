import asyncio
import hashlib
import logging
import math
import os
import zipfile
import io
import time
import mimetypes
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

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB Limit

ALLOWED_MIME_TYPES = [
    "application/pdf",
    "text/plain", "inode/x-empty", "application/csv",
    "image/jpeg", "image/png", "image/tiff", "image/webp",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
]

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


def secure_filename(filename: str) -> str:
    if not filename:
        return ""
    filename = re.sub(r"[^A-Za-z0-9_.-]", "_", filename)
    filename = filename.strip(" .")
    return filename or "unnamed_file"


def resolve_mime_from_filename(filename: str) -> str:
    ext = os.path.splitext(filename.lower())[1]
    if ext in EXT_MIME_MAP:
        return EXT_MIME_MAP[ext]
    guessed_type, _ = mimetypes.guess_type(filename)
    return guessed_type or "application/octet-stream"


def secure_mime_sniff_bytes(file_bytes: bytes, filename: str, fallback_mime: str) -> str:
    header = file_bytes[:12]

    if header.startswith(b"%PDF"):
        return "application/pdf"
    if header.startswith(b"\x89PNG"):
        return "image/png"
    if header.startswith(b"\xff\xd8"):
        return "image/jpeg"
    if header.startswith(b"II*\x00") or header.startswith(b"MM\x00*"):
        return "image/tiff"
    if header.startswith(b"RIFF") and len(header) >= 12 and header[8:12] == b"WEBP":
        return "image/webp"

    mime = fallback_mime
    if not mime or mime == "application/octet-stream":
        mime = resolve_mime_from_filename(filename)

    if mime in ["application/zip", "application/octet-stream", "application/x-zip-compressed"]:
        try:
            with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
                namelist = zf.namelist()
                if "word/document.xml" in namelist:
                    return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                elif "xl/workbook.xml" in namelist:
                    return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                elif "ppt/presentation.xml" in namelist:
                    return "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        except zipfile.BadZipFile:
            pass
    return mime or "application/octet-stream"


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

        # Accurate vault-wide status counts (independent of current page/filter)
        processing_statuses = [DocStatus.PROCESSING, DocStatus.PENDING]
        if hasattr(DocStatus, "QUEUED"):
            processing_statuses.append(getattr(DocStatus, "QUEUED"))

        all_count = base_query.count()
        completed_count = base_query.filter(DocumentRecord.status == DocStatus.COMPLETED).count()
        processing_count = base_query.filter(DocumentRecord.status.in_(processing_statuses)).count()
        failed_count = base_query.filter(DocumentRecord.status == DocStatus.FAILED).count()

        # Apply search and status filters for paginated results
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

        # Resolve page/page_size vs legacy skip/limit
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
        raise HTTPException(status_code=500, detail=str(e))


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
        raise HTTPException(status_code=500, detail=str(e))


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
        raise HTTPException(status_code=500, detail=str(e))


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
                "Cache-Control": "no-store",
            },
        )
    except Exception as e:
        logger.error(f"Failed to stream document {safe_name} for user {user_id}: {e}")
        raise HTTPException(status_code=404, detail=f"File not found in Supabase Storage: {str(e)}")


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
        raise HTTPException(status_code=500, detail="Database constraint violation. Please try renaming the file.")
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Upload Crash: {e}")
        raise HTTPException(status_code=500, detail=str(e))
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
    file_bytes = await file.read()

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 10MB.")

    mime_type = secure_mime_sniff_bytes(file_bytes, safe_name, file.content_type)
    is_text = mime_type.startswith("text/") or mime_type in ["inode/x-empty", "application/csv"]

    if mime_type not in ALLOWED_MIME_TYPES and not is_text:
        raise HTTPException(status_code=415, detail=f"Unsupported or unsafe file format: {mime_type}")

    return await asyncio.to_thread(_persist_uploaded_document, user_id, safe_name, file_bytes, mime_type)