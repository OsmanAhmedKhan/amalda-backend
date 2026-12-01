# Database Architecture & Persistence Strategy

* **Source Reference:** `backend/app/db/models.py`, `backend/app/db/session.py`, `backend/app/retrieval/vector_store.py`, `backend/app/services/memory_service.py`
* **Storage Engines:** Supabase PostgreSQL (`psycopg2`/`psycopg3` + SQLAlchemy), Supabase `pgvector` (`extensions.vector(768)`), Supabase Private Storage (Authenticated HTTP via `httpx`)

---

## 1. Unified Relational & Vector Architecture (Supabase PostgreSQL)

AMALDA consolidates relational application state, ingestion queues, conversation memory, and dense vector embeddings inside **Supabase PostgreSQL** with the `pgvector` extension enabled. Every tenant-facing table and vector chunk is strictly scoped by `user_id`.

```text
┌─────────────────────────────────┐       ┌─────────────────────────────────┐
│        document_records         │       │      conversation_threads       │
├─────────────────────────────────┤       ├─────────────────────────────────┤
│ id (PK, INT)                    │       │ id (PK, VARCHAR UUID)           │
│ user_id (INDEXED, TEXT)         │       │ user_id (INDEXED, TEXT)         │
│ filename (VARCHAR)              │       │ title (VARCHAR)                 │
│ file_hash (VARCHAR 64)          │       │ created_at (TIMESTAMPTZ)        │
│ file_type (VARCHAR)             │       └───────────────┬─────────────────┘
│ file_size (INT)                 │                       │ 1:N
│ status (ENUM)                   │                       │
│ storage_path (VARCHAR)          │       ┌───────────────▼─────────────────┐
│ deleted_at (TIMESTAMPTZ NULL)   │       │          chat_messages          │
│ created_at (TIMESTAMPTZ)        │       ├─────────────────────────────────┤
└────────────────┬────────────────┘       │ id (PK, INT)                    │
                 │ 1:N                    │ thread_id (FK, VARCHAR UUID)    │
                 │                        │ role (VARCHAR: user/assistant)  │
┌────────────────▼────────────────┐       │ content (TEXT)                  │
│          analysis_jobs          │       │ citations (JSON)                │
├─────────────────────────────────┤       │ created_at (TIMESTAMPTZ)        │
│ id (PK, VARCHAR UUID)           │       └─────────────────────────────────┘
│ document_id (FK, INT)           │
│ status (ENUM)                   │       ┌─────────────────────────────────┐
│ total_chunks (INT)              │       │          query_audits           │
│ completed_chunks (INT)          │       ├─────────────────────────────────┤
│ failed_chunks (INT)             │       │ id (PK, INT)                    │
│ created_at (TIMESTAMPTZ)        │       │ thread_id (FK, VARCHAR UUID)    │
└────────────────┬────────────────┘       │ execution_time_ms (FLOAT)       │
                 │ 1:N                    │ risk_level (VARCHAR)            │
┌────────────────▼────────────────┐       │ confidence_score (INT)          │
│           work_units            │       │ audit_metadata (JSON)           │
├─────────────────────────────────┤       │ created_at (TIMESTAMPTZ)        │
│ id (PK, VARCHAR UUID)           │       └─────────────────────────────────┘
│ job_id (FK, VARCHAR UUID)       │
│ chunk_index (INT)               │       ┌─────────────────────────────────┐
│ page_start (INT)                │       │  document_chunks (pgvector)     │
│ payload_text (TEXT)             │       ├─────────────────────────────────┤
│ status (ENUM)                   │       │ id (PK, TEXT)                   │
│ attempt_count (INT)             │       │ user_id (TEXT, INDEXED)         │
│ error_message (TEXT NULL)       │       │ filename (TEXT, NOT NULL)       │
└─────────────────────────────────┘       │ page_number (INT, DEFAULT 1)    │
                                          │ content (TEXT, NOT NULL)        │
                                          │ embedding (extensions.vector768)│
                                          │ created_at (TIMESTAMPTZ)        │
                                          └─────────────────────────────────┘
```

---

## 2. Multi-Tenant Vector Store (`document_chunks` on `pgvector`)

Managed directly by `VectorDatabase` in `backend/app/retrieval/vector_store.py`:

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

* **Embedding Model:** `gemini-embedding-001` (768 dimensions) via batched HTTP requests (`batch_size = 50`).
* **Tenant Isolation:** Chunk IDs are prefixed with `{user_id}_`, and every retrieval (`search`, `get_chunks_by_filename`) and deletion (`delete_document_embeddings`) enforces `WHERE user_id = %s`.
* **Distance Operator:** Cosine distance (`embedding OPERATOR(extensions.<=>) %s::extensions.vector`) over a candidate pool of `max(20, n_results * 3)` prior to Weighted Clean RRF (`0.80` Dense + `0.20` BM25) reranking.
* **Verified Retrieval Latency ($N = 50$ CUAD v1):** Mean `pgvector` dense query latency is `196.66 ms` (`~201.22 ms` including clean BM25 RRF reranking).

---

## 3. Connection Pooling & Concurrency Resilience

* **Connection Management:** PostgreSQL connections use pooled sessions with TCP keepalive probes to prevent idle cloud connection drops.
* **Verified Concurrency Stress Test:** Under a 25-thread simultaneous transaction burst (`db_stress_and_pooling.json`), `25 / 25` (`100.0%`) transactions completed without timeout or pool exhaustion (`538.16 ms` min, `7,034.64 ms` mean, `9,535.37 ms` max).

---

## 4. Object Storage (Supabase Private Storage) & Lifecycle

* **Engine:** Supabase Private Storage accessed over authenticated HTTPS (`httpx`).
* **Lifecycle:**
  1. **Upload:** FastAPI computes the file's SHA-256 hash for idempotent deduplication and uploads raw bytes to the tenant's private storage path.
  2. **Inline Viewing:** `/api/v1/documents/{filename}/download` streams binary bytes directly to the frontend PDF viewer with `Content-Disposition: inline`.
  3. **Synchronized Deletion:** Deleting a document marks the relational record deleted in PostgreSQL, removes the binary object from Supabase Private Storage, and executes `DELETE FROM document_chunks WHERE user_id = %s AND filename = %s` in `pgvector`.