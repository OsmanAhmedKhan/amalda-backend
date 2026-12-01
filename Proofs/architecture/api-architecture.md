# API Architecture & Security Specification

* **Source Reference:** `backend/app/api/v1/api_router.py`, `backend/app/api/v1/endpoints/`, `backend/app/core/security.py`, `backend/main.py`
* **Framework:** FastAPI `0.141.1`, Uvicorn ASGI, SlowAPI Rate Limiter, Pydantic v2

---

## 1. Security Architecture & Multi-Tenant Enforcement

All protected endpoints under `/api/v1/` enforce API key validation through FastAPI's dependency injection system, combined with per-tenant `user_id` scoping across relational tables, vector chunks, and private storage:

```python
# backend/app/core/security.py
async def get_api_key(api_key_header: str = Security(api_key_header)):
    if not api_key_header or not secrets.compare_digest(api_key_header, settings.API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header"
        )
    return api_key_header
```

* **Constant-Time Comparison:** Uses `secrets.compare_digest` to prevent timing side-channel attacks.
* **Header Isolation:** Enforced via the `X-API-Key` HTTP header.
* **Server-Side BFF Protection:** The frontend communicates with FastAPI through Next.js Server Actions / proxy routes so backend credentials (`BACKEND_API_KEY`, `DATABASE_URL`, LLM provider keys) are never exposed to client-side JavaScript.
* **Tenant Isolation:** Document queries, `pgvector` similarity searches (`WHERE user_id = %s`), and storage operations are strictly scoped by `user_id`.

---

## 2. API Endpoint Matrix

| Method | Path | Authentication | Rate Limit | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | None | None | Root service verification and uptime probe |
| `GET` | `/health` | None | None | Health check (Supabase PostgreSQL + `pgvector` connectivity & active LLM providers) |
| `GET` | `/api/v1/documents/` | `X-API-Key` | None | Tenant-scoped list of ingested documents |
| `POST` | `/api/v1/documents/upload` | `X-API-Key` | `10 req/min` | Multi-format upload, SHA-256 hash, Supabase Private Storage staging & async indexing |
| `GET` | `/api/v1/documents/{filename}/status` | `X-API-Key` | None | Ingestion status (`pending`, `processing`, `completed`) |
| `GET` | `/api/v1/documents/{filename}/chunks` | `X-API-Key` | None | Retrieve tenant-scoped `pgvector` chunks (`document_chunks`) and page metadata |
| `DELETE` | `/api/v1/documents/{filename}` | `X-API-Key` | None | Synchronized purge: PostgreSQL record, Supabase Private Storage object, and `pgvector` embeddings |
| `GET` | `/api/v1/documents/{filename}/download` | `X-API-Key` | None | Direct inline binary stream from Supabase Private Storage for the client PDF viewer |
| `POST` | `/api/v1/analyze/stream` | `X-API-Key` | None | Server-Sent Events (SSE) streaming Weighted Clean RRF + 5-node LangGraph analysis |

---

## 3. Server-Sent Events (SSE) Protocol (`/api/v1/analyze/stream`)

The streaming endpoint emits real-time node progress while **Weighted Clean Hybrid RRF** (`0.80` Dense `pgvector` + `0.20` stop-word-filtered `BM25Okapi`) and the 5-node LangGraph pipeline execute:

```text
Client ➔ POST /api/v1/analyze/stream
        │ (Body: {"query": "What is the indemnification cap?", "filename": "contract.pdf", "thread_id": "..."})
        │
Server ◄── 200 OK (Content-Type: text/event-stream)
        │
        ├── event: status   data: {"node": "retrieval",      "status": "Executing Weighted Clean Hybrid RRF (pgvector + BM25)..."}
        ├── event: status   data: {"node": "clause_agent",   "status": "Extracting contractual clauses..."}
        ├── event: status   data: {"node": "risk_agent",     "status": "Assessing statutory liabilities..."}
        ├── event: status   data: {"node": "judge_agent",    "status": "Synthesizing structured JudgeDecision verdict..."}
        ├── event: status   data: {"node": "verifier_agent", "status": "Auditing evidence entailment..."}
        ├── event: status   data: {"node": "trust_gate",     "status": "Calibrating response confidence..."}
        │
        └── event: complete data: {
                "final_verdict": "The contract caps liability at 12 months fees...",
                "risk_level": "MEDIUM",
                "risk_percentage": 45,
                "confidence_score": 92,
                "exposure_type": "Financial",
                "impact": "Medium",
                "likelihood": "Medium",
                "metadata_parties": "...",
                "metadata_jurisdiction": "...",
                "metadata_governing_law": "...",
                "original_text": "...",
                "xai_analysis": "...",
                "safe_alternative": "...",
                "strategic_action_plan": "..."
            }
```

> **Empirical Latency Performance:** Streaming provides immediate UI feedback while full multi-agent analysis completes in a median of `24.91 s` (`40.56 s` mean, including upstream provider failover cooldowns across $N = 50$ CUAD v1 contracts).