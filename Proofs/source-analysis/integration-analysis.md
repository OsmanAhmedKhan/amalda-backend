# End-to-End Integration Source Code Analysis

* **Files Analyzed:**

  * `amalda-frontend/src/app/api/analyze/stream/route.ts`

  * `amalda-frontend/src/app/actions/engine-actions.ts`

  * `amalda-frontend/src/proxy.ts`

  * `backend/app/api/v1/endpoints/analysis.py`

  * `backend/app/api/v1/endpoints/documents.py`

* **Integration Topology:** Cloudflare Pages (Next.js 16 BFF) $\leftrightarrow$ Stateless Render (FastAPI `0.141.1`) $\leftrightarrow$ Supabase Cloud (`PostgreSQL` + `pgvector` + Private Storage)

## 1. Authenticated SSE Streaming Event Bridge

The Server-Sent Events (SSE) bridge connects the Next.js 16 frontend to the 5-node LangGraph backend without exposing internal API keys or buffering intermediate progress:

1. **Tenant Session Verification:** The client React UI invokes `POST /api/analyze/stream` with the user's legal query, `thread_id`, and optional `document_ids`. `proxy.ts` and the route handler verify the **Supabase Auth** JWT cookie to resolve the authenticated tenant `user_id`.

2. **Upstream BFF Relay (`route.ts`):** The Next.js Route Handler opens an authenticated upstream `fetch` connection to FastAPI's `POST /api/v1/analyze/stream`, injecting the server-only `X-API-Key` header and tenant `user_id`.

3. **Unbuffered Chunk Piping:** Upstream SSE byte chunks from FastAPI are piped directly through a Web `ReadableStream` (`Content-Type: text/event-stream`, `Cache-Control: no-cache, no-transform`) to the client's `ReadableStreamDefaultReader`.

4. **Live Multi-Agent Trace & Completion:** The client parses incremental `event: status` frames (`clause_agent` $\to$ `risk_agent` $\to$ `judge_agent` $\to$ `verifier_agent` $\to$ `trust_gate`) in real time—masking the `24.91 s` median end-to-end pipeline latency—before rendering the final `event: complete` 14-field `JudgeDecision` JSON payload and calibrated Trust Gate confidence score.

## 2. Asynchronous Ingestion & Status Synchronization

Document upload and vector indexing are decoupled from the HTTP request lifecycle to prevent gateway timeouts on large or scanned contracts:

1. **Staging & Deduplication:** Upon upload, `engine-actions.ts` forwards the file through the authenticated BFF layer to `POST /api/v1/documents/upload`. FastAPI validates magic-byte MIME types across 9 supported formats, computes a SHA-256 deduplication hash, uploads the raw binary to **Supabase Private Object Storage**, inserts a `PENDING` row in `document_records`, and queues an `ingestion_jobs` entry for `workers/db_queue.py`.

2. **Client Polling Loop:** The document library UI enters a **TanStack Query** polling loop (`3.5 s` interval) querying the tenant-scoped document status endpoint.

3. **Completion & Activation:** Once the background worker finishes dual-track parsing (`PyMuPDF` + Tesseract OCR $< 50$ chars/page fallback), sliding-window chunking ($\approx 1,000$ chars, $\approx 200$-char overlap), `gemini-embedding-001` (`768-dim`, batch size `50`) vectorization, and `pgvector` upsert into `document_chunks`, `document_records.status` transitions atomically to `COMPLETED` and the UI enables the **Analyze** and **View PDF** actions.

## 3. Binary Streaming & Synchronized Cascade Deletion

* **Authenticated PDF Viewing:** Requesting a document preview calls `/api/documents/file`, which streams the encrypted binary from Supabase Private Storage through FastAPI and the Next.js BFF into an in-memory Blob URL for `CustomDocumentViewer.tsx` (`react-pdf`), enabling side-by-side quote verification.

* **Atomic Tenant Purge:** Triggering document deletion from the UI invokes a synchronized cascade that removes the `document_records` row, deletes the Supabase Private Storage object, and purges all tenant-scoped `document_chunks` vectors (`WHERE user_id = %s AND filename = %s`).