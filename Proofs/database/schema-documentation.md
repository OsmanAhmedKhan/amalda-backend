# Database Schema & Data Dictionary

* **Database Engine:** PostgreSQL 16 with `pgvector` Extension (Hosted on Supabase Cloud)
* **ORM / Drivers:** SQLAlchemy 2.0 + `psycopg2` / `psycopg3`
* **Source Reference:** `backend/app/db/models.py`, `backend/app/db/session.py`, `backend/app/retrieval/vector_store.py`, `backend/app/services/memory_service.py`

---

## 1. Relational Table Definitions & Data Dictionary

All tenant-facing tables are scoped by `user_id` to enforce multi-tenant data isolation.

### Table: `document_records`

Stores metadata, deduplication hashes, and lifecycle status for uploaded legal documents.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | Primary Key, Auto-increment | Internal numeric document identifier |
| `user_id` | `TEXT` | Indexed | Tenant owner identifier (Supabase Auth User ID) |
| `filename` | `VARCHAR` | Not Null, Indexed | Canonical filename scoped per tenant |
| `file_hash` | `VARCHAR(64)` | Not Null, Indexed | SHA-256 cryptographic digest for idempotent deduplication |
| `file_type` | `VARCHAR` | Not Null | Detected MIME type (e.g., `application/pdf`) |
| `file_size` | `INTEGER` | Not Null | File size in bytes |
| `status` | `ENUM` | Not Null, Default: `PENDING` | Enum: `PENDING`, `PROCESSING`, `COMPLETED`, `FAILED` |
| `storage_path` | `VARCHAR` | Nullable | Supabase Private Storage object path |
| `deleted_at` | `TIMESTAMPTZ` | Nullable | Soft-deletion timestamp |
| `created_at` | `TIMESTAMPTZ` | Default: `NOW()` | Ingestion initiation timestamp |

---

### Table: `conversation_threads`

Manages distinct multi-turn legal review sessions scoped per tenant.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | Primary Key | UUID v4 thread identifier |
| `user_id` | `TEXT` | Indexed | Tenant owner identifier |
| `title` | `VARCHAR` | Not Null | Human-readable title of the legal review session |
| `created_at` | `TIMESTAMPTZ` | Default: `NOW()` | Thread creation timestamp |

---

### Table: `chat_messages`

Stores individual conversation turns and structured citations, feeding the dual-tier short-term memory window (last 6 messages injected into LangGraph agent prompts).

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | Primary Key, Auto-increment | Unique message identifier |
| `thread_id` | `VARCHAR(36)` | Foreign Key (`conversation_threads.id`), Indexed | Association to parent conversation thread |
| `role` | `VARCHAR` | Not Null | Message speaker (`user` or `assistant`) |
| `content` | `TEXT` | Not Null | Full textual content of query or legal verdict |
| `citations` | `JSON` | Nullable | Structured JSON array of chunk IDs and quotes |
| `created_at` | `TIMESTAMPTZ` | Default: `NOW()` | Message dispatch timestamp |

---

### Table: `query_audits`

Captures analytical telemetry, risk scores, and execution metrics for every analysis turn.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | Primary Key, Auto-increment | Unique audit event identifier |
| `thread_id` | `VARCHAR(36)` | Foreign Key (`conversation_threads.id`), Indexed | Linked review session |
| `execution_time_ms` | `FLOAT` | Not Null | Total end-to-end pipeline execution time in ms |
| `risk_level` | `VARCHAR` | Not Null | Classified risk tier (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) |
| `confidence_score` | `INTEGER` | Not Null | Final calibrated confidence rating ($0 - 100$) |
| `audit_metadata` | `JSON` | Nullable | Serialized agent state, verification attempts, and Trust Gate flags |
| `created_at` | `TIMESTAMPTZ` | Default: `NOW()` | Audit record creation timestamp |

---

### Tables: `analysis_jobs` & `work_units`

Supports asynchronous chunk-level processing and retry tracking:

* **`analysis_jobs`**: Tracks high-level job state (`id`, `document_id`, `status`, `total_chunks`, `completed_chunks`, `failed_chunks`, `created_at`).
* **`work_units`**: Tracks individual chunk payloads (`id`, `job_id`, `chunk_index`, `page_start`, `payload_text`, `status`, `attempt_count`, `error_message`).

---

## 2. Vector Knowledge Table: `document_chunks` (`pgvector`)

Managed directly by `VectorDatabase` (`backend/app/retrieval/vector_store.py`) using `psycopg2` and the Supabase `pgvector` extension (`extensions.vector(768)`):

```sql
CREATE TABLE IF NOT EXISTS document_chunks (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    filename TEXT NOT NULL,
    page_number INTEGER DEFAULT 1,
    content TEXT NOT NULL,
    embedding extensions.vector(768),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_document_chunks_user_filename
    ON document_chunks (user_id, filename);
```

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `TEXT` | Primary Key | Tenant-prefixed chunk identifier (`{user_id}_{filename}_p{page}_{hash}`) |
| `user_id` | `TEXT` | Indexed (`idx_document_chunks_user_filename`) | Tenant isolation key enforced on all reads and deletes |
| `filename` | `TEXT` | Not Null, Indexed | Source document filename |
| `page_number` | `INTEGER` | Default: `1` | 1-indexed source page number for inline citation provenance |
| `content` | `TEXT` | Not Null | Extracted chunk text ($\approx 1,000$ characters) |
| `embedding` | `extensions.vector(768)` | 768-dim float vector | Dense embedding from Google `gemini-embedding-001` |
| `created_at` | `TIMESTAMPTZ` | Default: `NOW()` | Chunk indexing timestamp |

### Vector Query & Reranking Pattern

* **Candidate Retrieval:** Executes cosine distance search (`embedding OPERATOR(extensions.<=>) %s::extensions.vector`) filtered by `WHERE user_id = %s` (and optional `filename = ANY(%s)`) over a candidate pool of `max(20, n_results * 3)`.
* **Hybrid Reranking:** Combines `pgvector` dense ranks (`0.80` weight) with stop-word-filtered `BM25Okapi` sparse ranks (`0.20` weight, $k = 60$).
* **Verified Query Latency ($N = 50$ CUAD v1):** Mean `pgvector` dense query latency is `196.66 ms` ($\approx 201.22\text{ ms}$ with Weighted Clean RRF reranking).

---

## 3. Ingestion Progress Table: `ingestion_jobs`

Tracks page-level progression during multi-page PDF parsing and Tesseract OCR fallback sweeps:

* `id` (`SERIAL`, Primary Key): Unique ingestion job identifier
* `filename` (`VARCHAR`): Target document name
* `total_pages` (`INTEGER`): Total page count detected by PyMuPDF
* `processed_pages` (`INTEGER`): Count of pages chunked and vectorized
* `status` (`VARCHAR`): Execution state (`IN_PROGRESS`, `SUCCESS`, `ERROR`)