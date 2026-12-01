# Deployment Implementation Source Code Analysis

* **Files Analyzed:**
  * `backend/Dockerfile`
  * `backend/render.yaml`
  * `backend/requirements.txt`
  * `amalda-frontend/package.json`

* **Production Topology:** Three-Cloud Stateless Architecture (Cloudflare Pages + Stateless Render Docker + Supabase Cloud)

---

## 1. Stateless Backend Container Hardening (`backend/Dockerfile`)

* **Minimal Base Image:** Built on `python:3.12-slim` (Debian Slim) to minimize container image footprint and reduce attack surface.
* **Native OCR Runtime:** Pre-installs C++ runtime libraries for **Tesseract OCR** and **Poppler** in the Docker build layer to support dual-track parsing (`PyMuPDF` + $< 50$ chars/page OCR fallback) across 9 legal document formats.
* **Clean Dependency Layer:** Installs `requirements.txt` (including FastAPI `0.141.1`, Uvicorn ASGI, LangGraph, and `bm25s`/`rank_bm25`) with `--no-cache-dir` to keep the container filesystem lean.
* **Zero Local Model Footprint:** Eliminates local ONNX weights and local vector index binaries by offloading 768-dimensional embeddings to Google's `gemini-embedding-001` API and vector persistence to **Supabase `pgvector`**.

---

## 2. Stateless Render Compute Architecture (`backend/render.yaml`)

Unlike legacy stateful deployments that required mounted block disks for local vector stores, AMALDA's Render service is **100% stateless and ephemeral**:

* **Zero Persistent Volume Dependency:** No `/app/data` block disk is mounted; container restarts, rolling redeploys, and horizontal scaling occur with zero risk of vector index corruption or data loss.
* **Externalized Cloud State:**
  * **Relational & Vector Data:** Persisted in managed **Supabase PostgreSQL + `pgvector`** (`document_chunks`, `extensions.vector(768)`, indexed on `user_id` and `filename`).
  * **Raw Document Binaries:** Persisted in **Supabase Private Object Storage** via authenticated `httpx` requests.
* **Environment & Secret Isolation:** API keys (`X-API-Key`, Supabase credentials, Gemini/Groq/OpenRouter/Cloudflare provider keys) are injected strictly as encrypted Render environment variables.

---

## 3. Edge Frontend Deployment (`amalda-frontend/package.json`)

* **Cloudflare Pages Edge Hosting:** Deploys **Next.js 16 (App Router)** + **React 19** + **TailwindCSS v4** globally with automatic HTTPS/TLS 1.3 termination.
* **Server-Side BFF Security Boundary:** Next.js route handlers (`/api/analyze/stream`, `/api/documents/*`) inject the server-only `X-API-Key` header and tenant `user_id` (verified via Supabase Auth JWT in `proxy.ts`), ensuring zero backend secrets are ever exposed to the browser bundle.
* **Client Telemetry & Rendering:** Combines **TanStack Query** (`3.5 s` ingestion status polling) with an in-browser `react-pdf` viewer streaming authenticated binary blobs directly from Supabase Private Storage.