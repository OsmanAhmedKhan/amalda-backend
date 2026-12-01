# Database & Storage Implementation Source Code Analysis

* **Files Analyzed:**
  * `backend/app/db/models.py`
  * `backend/app/db/session.py`
  * `backend/app/retrieval/vector_store.py`
  * `backend/app/workers/db_queue.py`
  * `backend/app/services/memory_service.py`
* **Cloud Persistence Stack:** Supabase PostgreSQL + `pgvector` (`extensions.vector(768)`) + Supabase Private Object Storage

---

## 1. Unified Multi-Tenant Persistence Architecture

AMALDA consolidates relational state, conversational memory, audit telemetry, and dense vector embeddings inside a single **Supabase PostgreSQL** cluster, paired with **Supabase Private Object Storage** for raw document binaries:

1. **SQLAlchemy 2.0 Declarative Models (`models.py`):** Manages core multi-tenant domain tables (`document_records`, `conversation_threads`, `chat_messages`, `query_audits`, `analysis_jobs`, `work_units`, `ingestion_jobs`) scoped by indexed `user_id` columns.
2. **Direct `pgvector` & Queue Operations (`vector_store.py`, `db_queue.py`):** Executes low-overhead parameterized SQL for atomic job status transitions, batch vector upserts into `document_chunks`, and cosine distance (`<=>`) Top-20 candidate retrieval (`WHERE user_id = %s`).
3. **Supabase Private Object Storage (`httpx`):** Stores encrypted raw legal binaries across 9 supported formats (`storage_path`), streaming them inline to the in-browser `react-pdf` viewer on authenticated requests.

---

## 2. Multi-Tenant Schema & `pgvector` Evidence Model

* **Document & Job Lineage:** `document_records` tracks tenant `user_id`, `filename`, SHA-256 `file_hash` (for idempotent deduplication), `status` (`PENDING` $\to$ `COMPLETED`), `storage_path`, and soft-delete `deleted_at`.
* **Dual-Tier Conversational Memory:** `conversation_threads` and `chat_messages` (with JSONB `citations`) persist full thread history while `memory_service.py` loads the sliding short-term window (`history[-6:]`) into LangGraph.
* **Audit Telemetry:** `query_audits` records `execution_time_ms`, `risk_level`, calibrated `confidence_score`, and `audit_metadata` (including `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE` flags).
* **Vector Evidence Store (`document_chunks`):** Stores `id`, indexed `user_id`, `filename`, `page_number`, verbatim UTF-8 `content`, and 768-dimensional `gemini-embedding-001` vectors (`extensions.vector(768)`).
* **Synchronized Cascade Deletion:** Removing a document atomically purges its `document_records` row, its Supabase Private Storage object, and all tenant-scoped `document_chunks` vectors.

---

## 3. Ingestion Resilience, Concurrency & Pool Stress Verification

* **Background Queue Poller (`db_queue.py`):** `document_worker_loop` polls `ingestion_jobs` where `status = 'PENDING'`, routes files through the dual-track parser (`PyMuPDF` + Tesseract OCR fallback when $< 50$ chars/page), embeds chunks in HTTP batches of `50`, upserts vectors into `document_chunks`, and transitions `document_records.status` atomically to `COMPLETED`.
* **Failure Tracking:** Processing exceptions increment `attempt_count` and persist explicit traceback diagnostics in `error_message` without crashing the worker thread.
* **Connection Pool Concurrency (`db_stress_and_pooling.json`):** Validated under a 25-thread simultaneous burst load with **100.0% (`25 / 25`)** transaction completion (`538.16 ms` min, `7,034.64 ms` mean, `9,535.37 ms` max) and zero pool exhaustion.
* **Vector Query Latency ($N = 50$ CUAD v1):** Mean `pgvector` Top-20 cosine retrieval latency measured at **196.66 ms** ($\approx 201.22\text{ ms}$ including `80/20` Weighted Clean RRF reranking).