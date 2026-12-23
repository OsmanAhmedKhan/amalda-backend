import io
import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.security import require_root_admin, ROOT_ADMIN_EMAIL
from app.core.supabase_client import supabase_client
from app.api.v1.endpoints.documents import resolve_mime_from_filename
from app.db.session import get_db
from app.db.models import (
    DocumentRecord,
    DocStatus,
    ConversationThread,
    QueryAudit,
    UserPreference,
    DocumentMemory,
)

logger = logging.getLogger("AMALDA_API")
router = APIRouter()


@router.get("/overview")
def get_admin_overview(
    request: Request,
    admin_user: dict = Depends(require_root_admin),
    db: Session = Depends(get_db),
):
    """Real-time global telemetry, user directory, and document vault."""
    try:
        auth_users = supabase_client.list_auth_users()
        all_docs = (
            db.query(DocumentRecord)
            .order_by(DocumentRecord.created_at.desc())
            .all()
        )
        all_threads = db.query(ConversationThread).all()
        total_queries = db.query(QueryAudit).count()

        try:
            total_chunks = request.app.state.db.count() if request.app.state.db else 0
        except Exception:
            total_chunks = 0

        email_by_id: dict[str, str] = {}
        doc_count_by_user: dict[str, int] = {}
        thread_count_by_user: dict[str, int] = {}

        for d in all_docs:
            if d.user_id:
                doc_count_by_user[d.user_id] = doc_count_by_user.get(d.user_id, 0) + 1

        for t in all_threads:
            if t.user_id:
                thread_count_by_user[t.user_id] = thread_count_by_user.get(t.user_id, 0) + 1

        users_payload = []
        for u in auth_users:
            uid = u.get("id", "")
            email = u.get("email", "")
            email_by_id[uid] = email
            meta = u.get("user_metadata") or {}
            app_meta = u.get("app_metadata") or {}

            users_payload.append({
                "id": uid,
                "email": email,
                "full_name": meta.get("full_name") or meta.get("name") or "",
                "job_title": meta.get("job_title") or "",
                "organization": meta.get("organization") or "",
                "default_jurisdiction": meta.get("default_jurisdiction") or "",
                "risk_sensitivity": meta.get("risk_sensitivity") or "",
                "provider": app_meta.get("provider") or "email",
                "is_root_admin": email.lower() == ROOT_ADMIN_EMAIL,
                "email_confirmed": bool(u.get("email_confirmed_at")),
                "created_at": u.get("created_at"),
                "last_sign_in_at": u.get("last_sign_in_at"),
                "document_count": doc_count_by_user.get(uid, 0),
                "thread_count": thread_count_by_user.get(uid, 0),
            })

        users_payload.sort(key=lambda x: x.get("created_at") or "", reverse=True)

        docs_payload = [
            {
                "id": d.id,
                "user_id": d.user_id,
                "owner_email": email_by_id.get(d.user_id or "", "Unknown"),
                "filename": d.filename,
                "status": d.status.value if d.status else "UNKNOWN",
                "error_message": d.error_message,
                "created_at": d.created_at.isoformat() if d.created_at else None,
                "deleted_at": d.deleted_at.isoformat() if d.deleted_at else None,
            }
            for d in all_docs
        ]

        completed_docs = sum(1 for d in all_docs if d.status == DocStatus.COMPLETED)
        processing_docs = sum(
            1 for d in all_docs if d.status in (DocStatus.PENDING, DocStatus.PROCESSING)
        )
        failed_docs = sum(1 for d in all_docs if d.status == DocStatus.FAILED)

        return {
            "admin_email": admin_user.get("email"),
            "stats": {
                "total_users": len(users_payload),
                "total_documents": len(docs_payload),
                "completed_documents": completed_docs,
                "processing_documents": processing_docs,
                "failed_documents": failed_docs,
                "total_chunks": total_chunks,
                "total_threads": len(all_threads),
                "total_queries": total_queries,
            },
            "users": users_payload,
            "documents": docs_payload,
        }
    except Exception as e:
        logger.error(f"[Admin] Overview fetch failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to load admin overview.")


@router.get("/documents/{doc_id}/download")
def admin_download_document(
    doc_id: int,
    admin_user: dict = Depends(require_root_admin),
    db: Session = Depends(get_db),
):
    """Stream any user's original file bytes for inspection in the AMALDA Secure Viewer."""
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    try:
        file_bytes = supabase_client.get_file_bytes(record.filename, user_id=record.user_id)
        media_type = resolve_mime_from_filename(record.filename)
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=media_type,
            headers={
                "Content-Disposition": f'inline; filename="{record.filename}"',
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, no-store",
            },
        )
    except Exception as e:
        logger.error(f"[Admin] Failed to stream doc_id={doc_id}: {e}")
        raise HTTPException(status_code=404, detail="Document file not found in storage.")


@router.get("/documents/{doc_id}/chunks")
def admin_get_document_chunks(
    doc_id: int,
    request: Request,
    admin_user: dict = Depends(require_root_admin),
    db: Session = Depends(get_db),
):
    """Return extracted text chunks for any user's document (for Office, TXT, and TIFF viewer)."""
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    try:
        vector_db = request.app.state.db
        chunks = vector_db.get_chunks_by_filename(record.filename, user_id=record.user_id)
        return {
            "doc_id": doc_id,
            "filename": record.filename,
            "total_chunks": len(chunks),
            "chunks": chunks,
        }
    except Exception as e:
        logger.error(f"[Admin] Failed to fetch chunks for doc_id={doc_id}: {e}")
        raise HTTPException(status_code=500, detail="Unable to load document chunks.")


@router.delete("/documents/{doc_id}")
def hard_delete_document(
    doc_id: int,
    request: Request,
    admin_user: dict = Depends(require_root_admin),
    db: Session = Depends(get_db),
):
    """TRUE HARD DELETE: Purges Storage file, pgvector chunks, memories, jobs, and SQL record."""
    record = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Document record not found.")

    filename = record.filename
    owner_id = record.user_id

    try:
        supabase_client.delete_file(filename, user_id=owner_id)

        purged_chunks = 0
        if request.app.state.db:
            purged_chunks = request.app.state.db.delete_document_embeddings(
                filename, user_id=owner_id
            )

        db.query(DocumentMemory).filter(
            DocumentMemory.filename == filename,
            DocumentMemory.user_id == owner_id,
        ).delete(synchronize_session=False)

        db.execute(
            text("DELETE FROM ingestion_jobs WHERE filename = :fname"),
            {"fname": filename},
        )

        db.delete(record)
        db.commit()

        logger.warning(
            f"[Admin HARD DELETE] {admin_user.get('email')} permanently purged document "
            f"id={doc_id} filename='{filename}' owner='{owner_id}' chunks={purged_chunks}"
        )

        return {
            "status": "hard_deleted",
            "doc_id": doc_id,
            "filename": filename,
            "chunks_purged": purged_chunks,
        }
    except Exception as e:
        db.rollback()
        logger.error(f"[Admin] Hard delete document failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to delete document.")


@router.delete("/users/{user_id}")
def hard_delete_user(
    user_id: str,
    request: Request,
    admin_user: dict = Depends(require_root_admin),
    db: Session = Depends(get_db),
):
    """TRUE HARD DELETE CASCADE: Purges all user files, vectors, SQL data, and Supabase Auth account."""
    if user_id == admin_user.get("user_id"):
        raise HTTPException(
            status_code=403,
            detail="Cannot delete the active root administrator account.",
        )

    try:
        storage_files_deleted = supabase_client.delete_all_user_files(user_id)

        chunks_purged = 0
        if request.app.state.db:
            chunks_purged = request.app.state.db.delete_user_embeddings(user_id)

        user_docs = db.query(DocumentRecord).filter(DocumentRecord.user_id == user_id).all()
        docs_deleted = len(user_docs)
        for doc in user_docs:
            db.execute(
                text("DELETE FROM ingestion_jobs WHERE filename = :fname"),
                {"fname": doc.filename},
            )
            db.delete(doc)

        user_threads = (
            db.query(ConversationThread).filter(ConversationThread.user_id == user_id).all()
        )
        threads_deleted = len(user_threads)
        for thread in user_threads:
            db.delete(thread)

        db.query(DocumentMemory).filter(DocumentMemory.user_id == user_id).delete(
            synchronize_session=False
        )
        db.query(UserPreference).filter(UserPreference.user_id == user_id).delete(
            synchronize_session=False
        )
        db.commit()

        supabase_client.delete_auth_user(user_id)

        logger.warning(
            f"[Admin HARD DELETE USER] {admin_user.get('email')} permanently purged user_id={user_id} "
            f"(storage_files={storage_files_deleted}, docs={docs_deleted}, "
            f"chunks={chunks_purged}, threads={threads_deleted})"
        )

        return {
            "status": "hard_deleted",
            "user_id": user_id,
            "storage_files_deleted": storage_files_deleted,
            "documents_deleted": docs_deleted,
            "chunks_purged": chunks_purged,
            "threads_deleted": threads_deleted,
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"[Admin] Hard delete user failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to delete user account.")
