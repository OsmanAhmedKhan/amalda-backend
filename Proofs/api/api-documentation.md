# API Specification & Endpoint Documentation

* **Base Production URL:** `https://amalda-backend.onrender.com`
* **API Version:** `v1`
* **Authentication & Multi-Tenancy:** `X-API-Key` HTTP Header (constant-time `secrets.compare_digest` validation) + Tenant Scoping (`user_id` / Supabase JWT)
* **Content Types:** `application/json`, `multipart/form-data`, `text/event-stream`, `application/pdf`

---

## 1. Authentication & Tenant Isolation

Every request to protected endpoints under `/api/v1/` must include a valid authentication header:

```http
X-API-Key: <PROD_BACKEND_API_KEY>
```

Requests missing this header or presenting an invalid key are rejected immediately with `401 Unauthorized`:

```json
{
  "detail": "Invalid or missing X-API-Key header"
}
```

All document ingestion, vector retrieval (`document_chunks`), and conversation thread operations are strictly scoped per `user_id` so tenants cannot read or delete another tenant's documents or embeddings.

---

## 2. Health & Service Probes

### `GET /health`

Verifies backend operational status, Supabase PostgreSQL + `pgvector` connectivity, and configured `EnterpriseLLMGateway` providers.

**Response (`200 OK`):**

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "connected",
  "vector_store": "supabase_pgvector_ready",
  "active_providers": ["groq", "gemini", "openrouter", "cloudflare"]
}
```

---

## 3. Document Management Endpoints

### `POST /api/v1/documents/upload`

Uploads a document file, performs MIME validation, computes its SHA-256 hash for idempotent deduplication, stores raw bytes in Supabase Private Storage, and enqueues asynchronous parsing, chunking (~1,000 chars), and `gemini-embedding-001` (768-dim) indexing into Supabase `pgvector`.

* **Content-Type:** `multipart/form-data`
* **Rate Limit:** Enforced via `SlowAPI`
* **Form Parameters:**
  * `file`: Binary file upload (`PDF`, `DOCX`, `XLSX`, `PPTX`, `TXT`, `PNG`, `JPG`, `TIFF`, `WEBP`)

**Response (`200 OK`):**

```json
{
  "filename": "master_services_agreement.pdf",
  "file_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "file_size": 2048576,
  "status": "pending",
  "message": "Document staged and queued for processing."
}
```

---

### `GET /api/v1/documents/{filename}/status`

Retrieves the real-time ingestion and indexing status of a tenant's document.

**Response (`200 OK`):**

```json
{
  "filename": "master_services_agreement.pdf",
  "status": "completed",
  "total_pages": 24,
  "processed_pages": 24,
  "chunk_count": 86,
  "error": null
}
```

---

### `GET /api/v1/documents/{filename}/download`

Streams the raw document bytes from Supabase Private Storage through the authenticated backend to the frontend PDF viewer.

* **Response:** Binary stream
* **Response Headers:**
  * `Content-Type: application/pdf`
  * `Content-Disposition: inline; filename="master_services_agreement.pdf"`

---

### `DELETE /api/v1/documents/{filename}`

Executes a synchronized tenant-scoped purge across all storage tiers:

1. Marks the record as deleted in Supabase PostgreSQL (`document_records`).
2. Removes raw object bytes from Supabase Private Storage.
3. Deletes all matching tenant vectors (`WHERE user_id = %s AND filename = %s`) from Supabase `pgvector` (`document_chunks`).

**Response (`200 OK`):**

```json
{
  "filename": "master_services_agreement.pdf",
  "deleted": true,
  "purged_chunks": 86
}
```

---

## 4. Multi-Agent Analysis Streaming Endpoint

### `POST /api/v1/analyze/stream`

Executes **Weighted Clean Hybrid RRF** (`0.80` Dense `pgvector` + `0.20` stop-word-filtered `BM25Okapi`, $k = 60$, Top-6 chunks) followed by the 5-node LangGraph reasoning and verification pipeline (`clause_agent` $\to$ `risk_agent` $\to$ `judge_agent` $\to$ `verifier_agent` $\to$ `trust_gate`), streaming node progress and the final structured `JudgeDecision` over Server-Sent Events (SSE).

* **Content-Type:** `application/json`
* **Accept:** `text/event-stream`

**Request Body:**

```json
{
  "query": "What are the governing law and jurisdiction clauses?",
  "filename": "master_services_agreement.pdf",
  "thread_id": "4a28f72a-6058-4db8-8b9e-64d88e0b129b"
}
```

**SSE Stream Sequence:**

```text
event: status
data: {"node": "retrieval", "status": "Executing Weighted Clean Hybrid RRF (pgvector + BM25)..."}

event: status
data: {"node": "clause_agent", "status": "Extracting governing law and jurisdiction clauses..."}

event: status
data: {"node": "risk_agent", "status": "Assessing contractual liabilities and exposures..."}

event: status
data: {"node": "judge_agent", "status": "Synthesizing structured JudgeDecision verdict..."}

event: status
data: {"node": "verifier_agent", "status": "Auditing verdict faithfulness against retrieved context..."}

event: status
data: {"node": "trust_gate", "status": "Calibrating final confidence score..."}

event: complete
data: {
  "final_verdict": "This agreement is governed by the laws of the State of Delaware, with exclusive jurisdiction in New Castle County.",
  "risk_level": "LOW",
  "risk_percentage": 15,
  "confidence_score": 92,
  "exposure_type": "Compliance",
  "impact": "Low",
  "likelihood": "Low",
  "metadata_parties": "Acme Corp and Beta Solutions Inc",
  "metadata_jurisdiction": "Delaware, USA",
  "metadata_governing_law": "State of Delaware",
  "original_text": "Section 18.1: This Agreement shall be construed in accordance with the laws of the State of Delaware...",
  "xai_analysis": "The governing law clause specifies Delaware law without asymmetric venue terms, representing standard commercial risk.",
  "safe_alternative": "Maintain the bilateral Delaware governing law and venue clause.",
  "strategic_action_plan": "Confirm corporate standing and registered agent details in Delaware prior to execution."
}
```

> **Note:** If `verifier_agent` flags an unfaithful claim, the graph routes back to `judge_agent` for up to `2` total Judge passes. If unresolved after `2` passes, `trust_gate` preserves the verdict, sets `confidence_score` to `50`, and marks `verification_critique` as `"ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE"`.