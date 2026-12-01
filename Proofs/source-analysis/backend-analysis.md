# Backend Implementation Source Code Analysis

* **Files Analyzed:**
  * `backend/app/api/v1/api_router.py`
  * `backend/app/api/v1/endpoints/documents.py`
  * `backend/app/api/v1/endpoints/analysis.py`
  * `backend/app/core/security.py`
  * `backend/app/core/llm_gateway.py`
  * `backend/app/services/memory_service.py`
* **Runtime Target:** FastAPI `0.141.1` + Uvicorn ASGI (Stateless Render Docker, Python 3.12)

---

## 1. API Security, Multi-Tenancy & Routing Pattern

FastAPI enforces centralized authentication at the `v1` router mount point (`api_router.py`), ensuring no child endpoint can accidentally bypass API key verification:

```python
api_v1_router.include_router(
    documents.router,
    prefix="/documents",
    tags=["documents"],
    dependencies=[Depends(get_api_key)],
)
api_v1_router.include_router(
    analysis.router,
    prefix="/analyze",
    tags=["analysis"],
    dependencies=[Depends(get_api_key)],
)
```

* **Constant-Time Key Verification (`security.py`):** `get_api_key()` validates the server-injected `X-API-Key` header using `secrets.compare_digest()` to prevent timing side-channel attacks (`100.0%` pass rate across `4 / 4` auth scenarios in `api_verification_matrix.json`).
* **Multi-Tenant `user_id` Isolation:** Every document upload, binary stream, deletion, `pgvector` search, and chat thread query scopes database operations strictly by tenant `user_id` extracted from the verified Supabase Auth JWT session at the Next.js BFF layer.
* **Rate Limiting:** `SlowAPI` enforces upload and endpoint throttling (`10 req/min`) to protect upstream embedding and inference quotas.

---

## 2. Core API Endpoints & SSE Streaming

### Document Lifecycle (`endpoints/documents.py`)

* **Upload & Deduplication (`POST /api/v1/documents/upload`):** Performs magic-byte MIME validation across 9 supported formats, computes a SHA-256 hash to prevent duplicate per-tenant indexing, uploads the raw binary to Supabase Private Storage via `httpx`, creates a `PENDING` row in `document_records`, and dispatches the asynchronous `db_queue.py` ingestion worker.
* **Status Polling & Binary Streaming:** Exposes ingestion status endpoints (polled every `3.5 s` by TanStack Query) and authenticated inline binary streaming for the in-browser `react-pdf` viewer.
* **Synchronized Cascade Deletion:** Deleting a document atomically purges its `document_records` metadata, its Supabase Private Storage object, and all tenant-scoped `document_chunks` vectors in `pgvector`.

### Real-Time Analysis (`endpoints/analysis.py`)

* **SSE Stream (`POST /api/v1/analyze/stream`):**
  1. Loads the last 6 conversational turns (`history[-6:]`) from Supabase PostgreSQL via `memory_service.py`.
  2. Executes Weighted Clean RRF (`80/20`, $k = 60$) against tenant-scoped `pgvector` (`document_chunks`) to retrieve the Top-6 evidence chunks ($\approx 201.22\text{ ms}$ mean latency).
  3. Streams real-time Server-Sent Events (`event: status`) as each LangGraph node completes (`clause_agent` $\to$ `risk_agent` $\to$ `judge_agent` $\to$ `verifier_agent` $\to$ `trust_gate`), masking the `24.91 s` median end-to-end latency.
  4. Persists the turn to `chat_messages` and `query_audits` before emitting `event: complete` with the final 14-field `JudgeDecision` JSON payload.

---

## 3. Multi-Model Inference Gateway (`backend/app/core/llm_gateway.py`)

`EnterpriseLLMGateway` provides automated multi-provider failover and schema enforcement across all LangGraph agent calls:

* **Provider Failover Registry:**
  1. **Groq Cloud (Primary):** Llama 3.3 70B Versatile
  2. **Google Gemini:** Gemini 2.5 Flash / Pro
  3. **OpenRouter:** DeepSeek / Llama fallback pool
  4. **Cloudflare Workers AI:** Edge redundancy tier
* **Rate-Limit Cooldown & Circuit Breaking:**
  * HTTP `429` (rate-limit) responses place the affected provider on a timed cooldown and immediately route the request to the next healthy provider.
  * Authentication/fatal errors disable the provider for a `3600 s` window.
* **Structured Pydantic v2 Output:** Enforces the 14-field `JudgeDecision` and `VerificationReport` schemas via `with_structured_output()` with a deterministic JSON-extraction fallback.
* **Empirical Reliability ($N = 50$ CUAD v1):** Achieved `100.0%` (`50 / 50`) end-to-end analysis completion with zero dropped contracts across the Phase 3 multi-agent ablation suite.