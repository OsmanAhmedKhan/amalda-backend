# Comprehensive Architecture Source Code Analysis

* **Files Analyzed:**
  * `backend/main.py`
  * `backend/render.yaml`
  * `backend/Dockerfile`
  * `amalda-frontend/src/app/(workspace)/layout.tsx`
  * `amalda-frontend/src/proxy.ts`

---

## 1. System Boundary & Three-Cloud Topology

AMALDA operates as a stateless, multi-tenant, three-cloud decoupled architecture:

1. **Presentation & Edge Tier (Cloudflare Pages):** Next.js 16 (App Router, React 19) serves the legal workspace UI, in-browser `react-pdf` document viewer, TanStack Query status polling (`3.5 s`), and server-side BFF proxy routes.
2. **Stateless Compute Tier (Render Docker — Python 3.12):** FastAPI `0.141.1` + Uvicorn ASGI hosts the 5-node LangGraph multi-agent pipeline, Weighted Clean RRF (`80/20`) reranker, dual-track document parser (`PyMuPDF` + pre-installed Tesseract OCR), and background ingestion worker—with **zero local disk state**.
3. **Cloud Persistence & Auth Tier (Supabase Cloud):** Managed PostgreSQL stores multi-tenant relational tables (`user_id` indexed) alongside `pgvector` (`document_chunks`, `extensions.vector(768)`), while Supabase Private Object Storage holds encrypted raw legal binaries and Supabase Auth issues tenant JWT sessions.

### Communication Protocols

* **Client to Next.js BFF:** HTTPS requests with Supabase Auth JWT session cookies verified in `proxy.ts` (extracting tenant `user_id` for protected `(workspace)` routes).
* **BFF to FastAPI Backend:** HTTPS REST and Server-Sent Events (SSE) streams (`/api/v1/analyze/stream`) authenticated via server-injected `X-API-Key` headers validated in constant time (`secrets.compare_digest`) alongside tenant `user_id`.
* **Backend to Supabase PostgreSQL & `pgvector`:** Pooled PostgreSQL connections (`session.py`, verified at `25 / 25` concurrent threads) executing relational queries and cosine distance (`<=>`) vector search filtered by `WHERE user_id = %s`.
* **Backend to Supabase Private Storage:** Authenticated HTTP binary upload, download, and cascade deletion via `httpx`.
* **Backend to Cloud AI Cluster:** Batched HTTP embedding calls (`gemini-embedding-001`, 768-dim, batch size `50`) and multi-provider `EnterpriseLLMGateway` inference failover across **Groq**, **Google Gemini**, **OpenRouter**, and **Cloudflare Workers AI**.

---

## 2. Lifespan & Service Initialization (`backend/main.py`)

The FastAPI application manages runtime startup and shutdown via an async `lifespan` context manager:

* Verifies **Supabase PostgreSQL** and `pgvector` connectivity via `session.py`.
* Initializes `VectorDatabase` (`backend/app/retrieval/vector_store.py`) backed by `GeminiHTTPEmbeddingFunction` and Supabase `document_chunks`.
* Launches the background asynchronous document ingestion worker thread (`document_worker_loop` in `workers/db_queue.py`) polling `ingestion_jobs`.
* Registers `RequestIDMiddleware` for end-to-end request tracing and `CORSMiddleware` with an explicit origin allowlist.
* Mounts `SlowAPI` rate-limiting middleware and exception handlers (`10 req/min` upload throttling).
* Exposes stateless health checks and gracefully terminates background workers and database pool connections on container shutdown.