# Deployment Architecture: Cloud-Native Stateless Topology

* **Source Reference:** `backend/Dockerfile`, `backend/render.yaml`, `amalda-frontend/package.json`
* **Hosting Platforms:** Render (Stateless FastAPI Docker Container), Cloudflare Pages (Next.js 16 Frontend), Supabase (PostgreSQL + `pgvector` + Private Storage)

---

## 1. Cloud-Native Production Topology

```text
[End User Web Browser]
         │
         │ HTTPS / TLS 1.3
         ▼
┌────────────────────────────────────────────────────────┐
│           CLOUDFLARE PAGES EDGE PLATFORM               │
│                                                        │
│  - Next.js 16 App Router (React 19, TailwindCSS v4)    │
│  - Server Actions & Route Handlers (API Key Shield)    │
│  - Edge Static Asset CDN & In-Browser PDF Rendering    │
└───────────────────────────┬────────────────────────────┘
                            │
                            │ Secure HTTPS / SSE Calls (Header: X-API-Key)
                            ▼
┌────────────────────────────────────────────────────────┐
│              RENDER CONTAINER CLOUD (Stateless)        │
│             (amalda-backend.onrender.com)              │
│                                                        │
│  ┌──────────────────────────────────────────────────┐  │
│  │ Dockerized Container: python:3.12-slim           │  │
│  │ - Uvicorn ASGI Server (Port 10000)               │  │
│  │ - FastAPI Application Runtime & SlowAPI          │  │
│  │ - PyMuPDF (fitz) & Tesseract OCR C++ Engine      │  │
│  │ - Weighted Clean RRF (80/20 pgvector + BM25)     │  │
│  │ - LangGraph 5-Node Multi-Agent Engine            │  │
│  │ - Enterprise LLM Gateway (Multi-Provider)        │  │
│  └──────────────┬────────────────────────┬──────────┘  │
└─────────────────┼────────────────────────┼─────────────┘
                  │                        │
     psycopg Pool │                        │ HTTPS (httpx)
     & pgvector   │                        │
                  ▼                        ▼
┌─────────────────────────────────┐  ┌─────────────────────────────────┐
│     SUPABASE CLOUD PLATFORM     │  │    CLOUD INFERENCE & EMBEDDINGS │
│                                 │  │                                 │
│ - PostgreSQL Relational Tables  │  │ - Google Gemini Embedding API   │
│ - pgvector (document_chunks,    │  │   (gemini-embedding-001, 768-d) │
│   768-dim, user_id scoped)      │  │ - EnterpriseLLMGateway Failover:│
│ - Dual-Tier Persistent Memory   │  │   Groq, Gemini, OpenRouter,     │
│ - Private Object Storage        │  │   Cloudflare Workers AI         │
└─────────────────────────────────┘  └─────────────────────────────────┘
```

> **Why Stateless Backend Containers Matter:** Because all relational records, 768-dimensional vector embeddings (`document_chunks`), and raw document binaries are persisted in Supabase, the Render backend container requires no attached local persistent disk (unlike earlier local ChromaDB prototypes). Containers can restart, redeploy, or scale horizontally with zero risk of vector index loss.

---

## 2. Docker Build & Container Specification

Defined in `backend/Dockerfile`:

* **Base Image:** `python:3.12-slim` (Debian Bookworm).
* **System Packages:** `tesseract-ocr`, `libtesseract-dev`, `libmagic1`, `poppler-utils` (required for scanned PDF rasterization and OCR fallback).
* **Runtime:** Uvicorn ASGI server bound to port `10000`.
* **Security:** Runs under non-root container permissions; secrets are injected strictly via platform environment variables at runtime.

---

## 3. Infrastructure-as-Code (`backend/render.yaml`)

```yaml
services:
  - type: web
    name: amalda-backend
    env: docker
    region: ohio
    plan: starter
    envVars:
      - key: PORT
        value: 10000
      - key: DATABASE_URL
        sync: false
      - key: API_KEY
        sync: false
      - key: GEMINI_API_KEY
        sync: false
      - key: GROQ_API_KEY
        sync: false
      - key: OPENROUTER_API_KEY
        sync: false
```

All sensitive credentials (`DATABASE_URL`, `API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, and Supabase storage credentials) are managed as encrypted environment variables in the Render and Cloudflare Pages dashboards rather than committed to source control.