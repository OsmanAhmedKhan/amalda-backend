import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.security import get_current_user, ROOT_ADMIN_EMAIL
from app.core.supabase_client import supabase_client
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.db.models import (
    DocumentRecord,
    ConversationThread,
    UserPreference,
    DocumentMemory,
)

logger = logging.getLogger("AMALDA_API")
router = APIRouter()


@router.delete("/me")
@limiter.limit("3/hour")
def delete_my_account(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Self-service GDPR/DPDP account deletion (Audit 12.3).
    Atomically purges all Storage files, pgvector chunks, SQL records,
    chat history, preferences, and the Supabase Auth account.
    """
    user_id = current_user.get("user_id")
    email = (current_user.get("email") or "").strip().lower()

    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized.")

    if ROOT_ADMIN_EMAIL and email == ROOT_ADMIN_EMAIL:
        raise HTTPException(
            status_code=403,
            detail="Root administrator accounts cannot be self-deleted.",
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

        logger.info(
            f"[Account Self-Delete] Purged user_id={user_id} "
            f"(storage_files={storage_files_deleted}, docs={docs_deleted}, "
            f"chunks={chunks_purged}, threads={threads_deleted})"
        )

        return {"status": "deleted"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"[Account Self-Delete] Failed for user_id={user_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Unable to delete your account right now. Please try again.",
        )
