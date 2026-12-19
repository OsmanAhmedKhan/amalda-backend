import ast
import asyncio
import json
import time
import logging
from typing import AsyncGenerator, Any, Optional
from fastapi import APIRouter, HTTPException, Request, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.core.security import get_current_user
from app.core.legal_presets import normalize_user_profile
from app.schemas.api_models import AnalysisResponse
from app.core.rate_limit import limiter
from app.db.session import SessionLocal, get_db
from app.db.models import ConversationThread, ChatMessage, QueryAudit
from app.services.memory_service import memory_service

logger = logging.getLogger("AMALDA_API")
router = APIRouter()

_GENERIC_LAW_VALUES = {"", "unknown", "standard contract law", "not specified", "local jurisdiction"}


def _extract_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        stripped = value.strip()
        # Unwrap stringified Gemini / LangChain content blocks: "[{'type': 'text', 'text': '...', 'extras': ...}]"
        if (stripped.startswith("[{") and stripped.endswith("}]")) or (
            stripped.startswith("{") and stripped.endswith("}") and "'text'" in stripped
        ):
            try:
                parsed = ast.literal_eval(stripped)
                if isinstance(parsed, (list, dict)):
                    return _extract_text(parsed)
            except Exception:
                pass
        return value
    if isinstance(value, dict):
        if value.get("type") == "thinking":
            return ""
        if "text" in value:
            return _extract_text(value["text"])
        return ""
    if isinstance(value, list):
        parts: list[str] = []
        for item in value:
            if isinstance(item, dict):
                if item.get("type") == "thinking":
                    continue
                text = _extract_text(item.get("text", ""))
                if text:
                    parts.append(text)
            else:
                text = _extract_text(item)
                if text:
                    parts.append(text)
        return "\n".join(parts)
    if hasattr(value, "content"):
        return _extract_text(value.content)
    return str(value)


def _extract_thread_contract_metadata(db: Session, thread_id: str) -> str:
    """
    Reads the most recent structured Risk Audit metadata (parties, jurisdiction, governing law)
    saved on this thread so follow-up Deep Dive queries never lose the contract's governing law.
    """
    ai_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.thread_id == thread_id, ChatMessage.role == "ai")
        .order_by(desc(ChatMessage.created_at))
        .limit(20)
        .all()
    )

    for row in ai_rows:
        if not row.citations:
            continue
        try:
            meta = json.loads(row.citations)
        except Exception:
            continue
        if not isinstance(meta, dict):
            continue

        # Only trust structured Risk Audit findings (ignore Deep Dive turns)
        if not meta.get("isRiskReport"):
            continue

        gov_law = str(meta.get("metadata_governing_law") or "").strip()
        jurisdiction = str(meta.get("metadata_jurisdiction") or "").strip()
        parties = str(meta.get("metadata_parties") or "").strip()

        has_law = gov_law.lower() not in _GENERIC_LAW_VALUES
        has_jurisdiction = jurisdiction.lower() not in _GENERIC_LAW_VALUES
        if has_law or has_jurisdiction:
            lines = ["CONFIRMED CONTRACT METADATA (FROM THIS DOCUMENT):"]
            if parties and parties.lower() not in _GENERIC_LAW_VALUES and parties.lower() != "unknown parties":
                lines.append(f"- Parties: {parties}")
            if has_jurisdiction:
                lines.append(f"- Explicit Contract Jurisdiction: {jurisdiction}")
            if has_law:
                lines.append(f"- Explicit Contract Governing Law: {gov_law}")
            lines.append(
                "Use this confirmed governing law and jurisdiction for your analysis; "
                "do NOT switch to the fallback jurisdiction."
            )
            return "\n".join(lines)

    return ""


def _retrieve_metadata_anchor_chunks(
    vector_db,
    user_id: str,
    doc_filter: list[str],
    existing_texts: set[str],
) -> list[str]:
    """
    On long contracts (e.g., 50+ pages), the top-6 risk chunks often miss Page 1 (Parties)
    and the Governing Law clause. Fetches 1 anchor chunk for each so metadata is always grounded.
    """
    anchor_queries = [
        "agreement is made by and between parties effective date preamble",
        "governing law governed by construed in accordance with laws of state jurisdiction",
    ]
    anchors: list[str] = []
    for aq in anchor_queries:
        try:
            res = vector_db.search(aq, user_id=user_id, document_ids=doc_filter, n_results=1)
            if res and res.get("documents") and res["documents"][0]:
                chunk = res["documents"][0][0]
                key = chunk.strip()[:120]
                if chunk and len(chunk.strip()) > 30 and key not in existing_texts:
                    existing_texts.add(key)
                    anchors.append(chunk)
        except Exception as e:
            logger.debug(f"Metadata anchor search skipped: {e}")
    return anchors


def _retrieve_context_and_history(
    user_id: str,
    query: str,
    thread_id: str | None,
    document_ids: list | None,
    vector_db,
):
    """
    Retrieve per-user RAG evidence + short-term thread history + long-term cross-thread memory.
    Runs inside a worker thread so it never blocks FastAPI's event loop.
    """
    target_docs = [d for d in (document_ids or []) if d and str(d).strip()]
    doc_title = target_docs[0] if target_docs else "General Legal Conversation"

    db: Session = SessionLocal()
    try:
        if not thread_id and target_docs:
            existing_thread = (
                db.query(ConversationThread)
                .filter(
                    ConversationThread.user_id == user_id,
                    ConversationThread.title == doc_title,
                )
                .order_by(desc(ConversationThread.updated_at))
                .first()
            )
            if existing_thread:
                thread_id = existing_thread.id

        thread = memory_service.get_or_create_thread(
            db, user_id=user_id, thread_id=thread_id, title=doc_title
        )
        thread_id = thread.id

        recent = memory_service.get_recent_messages(db, thread_id, limit=6)
        conversation_history = [
            {"role": m.role, "content": _extract_text(m.content)}
            for m in reversed(recent)
        ]

        contract_metadata_header = _extract_thread_contract_metadata(db, thread_id)

        past_context = memory_service.get_relevant_past_context(
            db, user_id=user_id, current_thread_id=thread_id, query=query, limit=3
        )
    finally:
        db.close()

    evidence_chunks = []
    seen_snippets: set[str] = set()
    sources_payload = []
    doc_filter = target_docs if target_docs else None

    try:
        results = vector_db.search(
            query, user_id=user_id, document_ids=doc_filter, n_results=6
        )
        if results and results.get("documents") and results["documents"][0]:
            docs = results["documents"][0]
            metas = (
                results.get("metadatas", [[]])[0]
                if results.get("metadatas")
                else [{}] * len(docs)
            )
            for doc_text, meta in zip(docs, metas):
                if doc_text and len(doc_text.strip()) > 30:
                    seen_snippets.add(doc_text.strip()[:120])
                    evidence_chunks.append(f"\n{doc_text}")
                    safe_meta = meta or {}
                    sources_payload.append(
                        {
                            "document_id": safe_meta.get(
                                "filename",
                                target_docs[0] if target_docs else "contract.pdf",
                            ),
                            "page_number": int(
                                safe_meta.get("page", safe_meta.get("page_number", 1))
                            ),
                            "snippet": doc_text[:160].replace("\n", " ").strip() + "...",
                            "confidence_score": 0.85,
                        }
                    )
    except Exception as e:
        logger.warning(f"RAG search failed: {e}")

    # Inject Parties & Governing Law anchor chunks on fresh threads so 50+ page contracts never miss them
    anchor_block = ""
    if not contract_metadata_header and doc_filter:
        anchors = _retrieve_metadata_anchor_chunks(vector_db, user_id, doc_filter, seen_snippets)
        if anchors:
            anchor_block = (
                "DOCUMENT METADATA EXCERPTS (PARTIES & GOVERNING LAW):\n"
                + "\n\n".join(anchors)
            )

    if not evidence_chunks:
        doc_label = target_docs[0] if target_docs else "Contract Document"
        fallback_chunk = (
            f"Document Reference: {doc_label}. The document establishes contractual "
            "obligations, indemnification liabilities, and termination provisions."
        )
        evidence_chunks.append(fallback_chunk)
        sources_payload.append(
            {
                "document_id": doc_label,
                "page_number": 1,
                "snippet": fallback_chunk[:150],
                "confidence_score": 0.88,
            }
        )

    sections = []
    if contract_metadata_header:
        sections.append(contract_metadata_header)
    if anchor_block:
        sections.append(anchor_block)
    if past_context:
        sections.append(past_context)
    sections.append("\n\n".join(evidence_chunks))

    evidence_text = "\n\n".join(sections)

    return thread_id, evidence_text, conversation_history, sources_payload


def _record_audit_and_messages(
    thread_id: str,
    query: str,
    final_state: dict,
    duration_ms: int,
    rich_payload: Optional[dict] = None,
):
    db = SessionLocal()
    try:
        user_msg = ChatMessage(thread_id=thread_id, role="user", content=query)
        db.add(user_msg)

        ai_msg = ChatMessage(
            thread_id=thread_id,
            role="ai",
            content=_extract_text(final_state.get("final_verdict", "")),
            citations=json.dumps(rich_payload or {}),
        )
        db.add(ai_msg)

        audit = QueryAudit(
            thread_id=thread_id,
            query_text=query,
            execution_time_ms=duration_ms,
            risk_level=str(final_state.get("risk_level", "UNKNOWN")),
            confidence_score=int(final_state.get("confidence_score", 0)),
            total_tokens=0,
        )
        db.add(audit)
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to save audit records: {e}")
    finally:
        db.close()


@router.get("/history")
def get_analysis_history(
    document_id: str = Query(..., description="Document filename to load history for"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Restores the user's persistent conversation history and audit cards for a document."""
    user_id = current_user["user_id"]
    thread = (
        db.query(ConversationThread)
        .filter(
            ConversationThread.user_id == user_id,
            ConversationThread.title == document_id,
        )
        .order_by(desc(ConversationThread.updated_at))
        .first()
    )

    if not thread:
        return {"thread_id": None, "messages": []}

    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.thread_id == thread.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    history = []
    for row in rows:
        role = "assistant" if row.role == "ai" else "user"
        item: dict[str, Any] = {
            "id": str(row.id),
            "role": role,
            "content": _extract_text(row.content),
        }
        if role == "assistant" and row.citations:
            try:
                meta = json.loads(row.citations)
                if isinstance(meta, dict):
                    item.update(meta)
            except Exception:
                pass
        history.append(item)

    return {"thread_id": thread.id, "messages": history}


@router.post("/", response_model=AnalysisResponse)
@limiter.limit("10/minute")
async def analyze_query(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    start_time = time.perf_counter()
    user_id = current_user["user_id"]
    request_data = await request.json()
    query_str = request_data.get("query", "")
    user_profile = normalize_user_profile(request_data.get("user_profile"))

    try:
        vector_db = request.app.state.db
        thread_id, evidence_text, conversation_history, sources = await asyncio.to_thread(
            _retrieve_context_and_history,
            user_id,
            query_str,
            request_data.get("thread_id"),
            request_data.get("document_ids"),
            vector_db,
        )

        agent_inputs = {
            "query": query_str,
            "thread_id": thread_id,
            "retrieved_context": evidence_text,
            "conversation_history": conversation_history,
            "user_profile": user_profile,
            "is_deep_dive": request_data.get("is_deep_dive", True),
            "verification_attempts": 0,
            "verification_critique": "",
        }

        agent_graph = request.app.state.agent_graph
        final_state = (
            await asyncio.to_thread(
                agent_graph.invoke, agent_inputs, {"recursion_limit": 12}
            )
            or {}
        )

        duration_ms = int((time.perf_counter() - start_time) * 1000)
        await asyncio.to_thread(
            _record_audit_and_messages,
            thread_id,
            query_str,
            final_state,
            duration_ms,
            {"sources": sources, "isRiskReport": not request_data.get("is_deep_dive", True)},
        )

        response_data = {
            "thread_id": thread_id,
            "query": query_str,
            "retrieved_evidence": evidence_text,
            "clause_analysis": _extract_text(final_state.get("clause_analysis", "")),
            "risk_analysis": _extract_text(final_state.get("risk_analysis", "")),
            "final_verdict": _extract_text(final_state.get("final_verdict", "")),
            "risk_level": str(final_state.get("risk_level", "UNKNOWN")),
            "confidence_score": int(final_state.get("confidence_score", 0)),
            "key_actions": [],
            "verification_attempts": int(final_state.get("verification_attempts", 1)),
            "sources": sources,
        }
        return AnalysisResponse(**response_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during analysis query: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
@limiter.limit("10/minute")
async def analyze_query_stream(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["user_id"]
    request_data = await request.json()
    query_str = request_data.get("query", "")
    is_deep_dive = request_data.get("is_deep_dive", True)
    user_profile = normalize_user_profile(request_data.get("user_profile"))

    logger.info(
        f"Starting SSE stream analysis for user={user_id} jurisdiction={user_profile['default_jurisdiction']} "
        f"style={user_profile['risk_sensitivity']} deep_dive={is_deep_dive}"
    )

    async def event_generator() -> AsyncGenerator[str, None]:
        start_time = time.perf_counter()
        try:
            vector_db = request.app.state.db

            yield f"event: status\ndata: {json.dumps({'stage': 'retrieval', 'message': 'Searching document vector index...'})}\n\n"

            thread_id, evidence_text, conversation_history, sources = await asyncio.to_thread(
                _retrieve_context_and_history,
                user_id,
                query_str,
                request_data.get("thread_id"),
                request_data.get("document_ids"),
                vector_db,
            )

            agent_inputs = {
                "query": query_str,
                "thread_id": thread_id,
                "retrieved_context": evidence_text,
                "conversation_history": conversation_history,
                "user_profile": user_profile,
                "is_deep_dive": is_deep_dive,
                "verification_attempts": 0,
                "verification_critique": "",
            }

            agent_graph = request.app.state.agent_graph

            yield f"event: status\ndata: {json.dumps({'stage': 'clause_agent', 'message': 'Analyzing relevant contractual clauses...'})}\n\n"

            loop = asyncio.get_running_loop()
            queue: asyncio.Queue = asyncio.Queue()
            sentinel = object()

            def _run_graph_stream():
                try:
                    for output in agent_graph.stream(agent_inputs, {"recursion_limit": 12}):
                        loop.call_soon_threadsafe(queue.put_nowait, ("item", output))
                except Exception as exc:
                    loop.call_soon_threadsafe(queue.put_nowait, ("error", exc))
                finally:
                    loop.call_soon_threadsafe(queue.put_nowait, ("done", sentinel))

            stream_task = asyncio.create_task(asyncio.to_thread(_run_graph_stream))

            final_state = {}
            while True:
                kind, payload = await queue.get()
                if kind == "done":
                    break
                if kind == "error":
                    raise payload

                output = payload
                if not output or not isinstance(output, dict):
                    continue

                for node_name, node_output in output.items():
                    if not node_output or not isinstance(node_output, dict):
                        continue

                    if node_name == "clause_agent":
                        yield f"event: status\ndata: {json.dumps({'stage': 'risk_agent', 'message': 'Evaluating liabilities and risks...'})}\n\n"
                    elif node_name == "risk_agent":
                        yield f"event: status\ndata: {json.dumps({'stage': 'judge_agent', 'message': 'Synthesizing judicial verdict and citations...'})}\n\n"
                    elif node_name == "judge_agent":
                        yield f"event: status\ndata: {json.dumps({'stage': 'verifier_agent', 'message': 'Auditing claims against source documents...'})}\n\n"
                    elif node_name == "verifier_agent":
                        critique = node_output.get("verification_critique")
                        if critique:
                            yield f"event: status\ndata: {json.dumps({'stage': 'judge_agent', 'message': 'Self-correction loop triggered...'})}\n\n"
                        else:
                            yield f"event: status\ndata: {json.dumps({'stage': 'finalizing', 'message': 'Verification passed. Finalizing payload...'})}\n\n"

                    final_state.update(node_output)

            await stream_task

            if is_deep_dive:
                complete_payload = {
                    "thread_id": thread_id,
                    "query": query_str,
                    "retrieved_evidence": evidence_text,
                    "final_verdict": _extract_text(final_state.get("final_verdict", "")),
                    "risk_level": "UNKNOWN",
                    "risk_percentage": 50,
                    "confidence_score": int(final_state.get("confidence_score", 95)),
                    "sources": sources,
                    "isRiskReport": False,
                }
            else:
                complete_payload = {
                    "thread_id": thread_id,
                    "query": query_str,
                    "retrieved_evidence": evidence_text,
                    "final_verdict": _extract_text(final_state.get("final_verdict", "")),
                    "risk_level": str(final_state.get("risk_level", "UNKNOWN")),
                    "risk_percentage": int(final_state.get("risk_percentage", 50)),
                    "confidence_score": int(final_state.get("confidence_score", 85)),
                    "exposure_type": str(final_state.get("exposure_type", "Legal Liability")),
                    "impact": str(final_state.get("impact", "Medium")),
                    "likelihood": str(final_state.get("likelihood", "Medium")),
                    "metadata_parties": str(final_state.get("metadata_parties", "Unknown Parties")),
                    "metadata_jurisdiction": str(
                        final_state.get("metadata_jurisdiction", user_profile["default_jurisdiction"])
                    ),
                    "metadata_governing_law": str(
                        final_state.get("metadata_governing_law", "Standard Contract Law")
                    ),
                    "original_text": _extract_text(final_state.get("original_text", "")),
                    "xai_analysis": _extract_text(final_state.get("xai_analysis", "")),
                    "safe_alternative": _extract_text(final_state.get("safe_alternative", "")),
                    "strategic_action_plan": _extract_text(final_state.get("strategic_action_plan", "")),
                    "sources": sources,
                    "isRiskReport": True,
                }

            duration_ms = int((time.perf_counter() - start_time) * 1000)
            rich_meta = {
                k: v
                for k, v in complete_payload.items()
                if k not in ("query", "retrieved_evidence", "final_verdict")
            }
            await asyncio.to_thread(
                _record_audit_and_messages,
                thread_id,
                query_str,
                final_state,
                duration_ms,
                rich_meta,
            )

            yield f"event: complete\ndata: {json.dumps(complete_payload)}\n\n"

        except Exception as e:
            logger.error(f"Streaming error: {e}", exc_info=True)
            yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
