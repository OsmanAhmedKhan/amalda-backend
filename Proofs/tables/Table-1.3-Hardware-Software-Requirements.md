# Table 1.3: Hardware and Software Requirements Matrix

The hardware and software environment specifications reflect the stateless, multi-tenant three-cloud production architecture of AMALDA on **Cloudflare Pages**, **Render Docker**, and **Supabase Cloud**, as defined in `Dockerfile`, `render.yaml`, `requirements.txt`, and `package.json`.

## 1. Hardware & Cloud Infrastructure Requirements

| Component | Minimum Specification (Development) | Recommended Specification (Production) | Production Cloud Provisioning |
| :--- | :--- | :--- | :--- |
| **CPU Architecture** | x86_64 / ARM64, 4 Cores @ 2.5 GHz | x86_64, 8 Cores @ 3.2 GHz | Stateless Render Docker Instance (Shared vCPU, Linux 6.6) |
| **RAM (Memory)** | 8 GB DDR4 | 16 GB DDR4 | 512 MB to 2 GB container RAM (zero local ONNX/vector index overhead) |
| **Compute Storage** | 10 GB SSD | 50 GB NVMe SSD | **Ephemeral / Stateless Container** (zero mounted block disk; zero local vector state) |
| **Managed Database & Vector Store** | Local PostgreSQL + `pgvector` | Managed PostgreSQL 16 + `pgvector` | **Supabase PostgreSQL + `pgvector`** (`extensions.vector(768)`, `25 / 25` pool stress verified) |
| **Object Storage** | Local directory emulation | Private cloud object storage | **Supabase Private Object Storage** (encrypted raw binaries via authenticated `httpx`) |
| **Network Bandwidth** | 10 Mbps broadband | 100 Mbps low-latency uplink | 1 Gbps cloud interconnect + Cloudflare Pages Global Edge CDN |

## 2. Software Requirements (Backend Platform)

| Software / Package | Version Specification | Purpose in System | Configuration / Source Reference |
| :--- | :--- | :--- | :--- |
| **Base Operating System** | Debian 12 (Bookworm) Slim | Minimal stateless container OS | `backend/Dockerfile` (`python:3.12-slim`) |
| **Python Runtime** | Python 3.12.x | Backend language environment | `backend/Dockerfile` |
| **FastAPI** | `0.141.1` | Asynchronous REST and SSE web framework | `backend/requirements.txt` |
| **Uvicorn** | `0.34.0` (standard) | ASGI web server implementation | `backend/main.py`, `render.yaml` |
| **LangGraph** | `^0.2.x` | Stateful 5-node multi-agent graph orchestration | `backend/app/agents/graph.py` |
| **LangChain Core** | `^0.3.x` | Base abstractions and Pydantic v2 structured output | `backend/requirements.txt` |
| **Google Gemini Embeddings** | `gemini-embedding-001` (HTTP API) | Cloud 768-dim dense embeddings (batch size `50`) | `backend/app/retrieval/vector_store.py` |
| **Supabase `pgvector`** | `extensions.vector(768)` | Multi-tenant cosine similarity (`<=>`) vector store | `backend/app/retrieval/vector_store.py` |
| **BM25Okapi (`rank-bm25`)** | `0.2.2` | Stop-word-filtered sparse lexical reranker (`20%` RRF) | `backend/app/retrieval/vector_store.py` |
| **PyMuPDF (`fitz`)** | `1.25.3` | Native PDF text extraction & 300 DPI rasterization | `backend/app/parsers/pdf_parser.py` |
| **Tesseract OCR** | `5.3.x` + `pytesseract` | Automatic OCR fallback ($< 50$ chars/page) & raster scans | `backend/Dockerfile` (`tesseract-ocr`) |
| **python-docx** | `1.1.2` | Microsoft Word document text extraction | `backend/app/parsers/extractors.py` |
| **openpyxl** | `3.1.5` | Microsoft Excel spreadsheet extraction | `backend/app/parsers/extractors.py` |
| **python-pptx** | `1.0.2` | Microsoft PowerPoint extraction | `backend/app/parsers/extractors.py` |
| **python-magic** | `0.4.27` | Magic-byte MIME signature validation | `backend/app/parsers/registry.py` |
| **SQLAlchemy** | `2.0.38` | Multi-tenant ORM for documents, threads, and audits | `backend/app/db/models.py` |
| **psycopg3 / psycopg2** | `3.2.4` / `2.9.10` | Pooled PostgreSQL & `pgvector` database drivers | `backend/app/db/session.py` |
| **httpx** | `0.28.x` | Authenticated HTTP client for Supabase Storage & Gemini API | `backend/app/retrieval/vector_store.py`, `endpoints/documents.py` |
| **SlowAPI** | `0.1.9` | Token-bucket rate limiting (`10 req/min` upload throttling) | `backend/main.py` |

## 3. Software Requirements (Frontend Platform)

| Software / Package | Version Specification | Purpose in System | Configuration / Source Reference |
| :--- | :--- | :--- | :--- |
| **Edge Hosting & Runtime** | Cloudflare Pages / Node.js 20.x LTS | Global CDN & server-side BFF execution | Cloudflare Pages Deployment |
| **Next.js** | `16.0.x` (App Router) | Full-stack web framework & BFF proxy routes | `amalda-frontend/package.json` |
| **React** | `19.0.x` | Reactive UI component library | `amalda-frontend/package.json` |
| **TypeScript** | `5.x` | Static typing and interface contracts | `amalda-frontend/tsconfig.json` |
| **TailwindCSS** | `v4.x` | Utility-first CSS styling engine | `amalda-frontend/src/app/globals.css` |
| **Lucide React** | `0.475.x` | Unified iconography suite | `amalda-frontend/package.json` |
| **react-pdf / pdfjs-dist** | `9.2.x` / `4.8.x` | In-browser authenticated PDF viewer (`50%`–`200%` zoom) | `amalda-frontend/src/components/CustomDocumentViewer.tsx` |
| **@tanstack/react-query** | `5.66.x` | Client-side async state synchronization (`3.5 s` polling) | `amalda-frontend/package.json` |
| **Supabase Auth (`@supabase/ssr`)** | `^0.5.x` / `@supabase/supabase-js` | JWT session management & tenant `user_id` guard | `amalda-frontend/src/proxy.ts` |