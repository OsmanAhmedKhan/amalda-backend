<div align="center">

# ⚖️ AMALDA

### Adaptive Multi-Agent Legal Document Analysis

**Evidence-grounded analysis of legal documents through Weighted Clean Hybrid RRF retrieval, 5-node LangGraph multi-agent reasoning, and bounded NLI claim verification.**

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&labelColor=0D1117&logo=python&logoColor=white" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/FastAPI-0.141.1-009688?style=for-the-badge&labelColor=0D1117&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/LangGraph-5--Node_StateGraph-8B5CF6?style=for-the-badge&labelColor=0D1117" alt="LangGraph" />
  <img src="https://img.shields.io/badge/Supabase-PostgreSQL_%2B_pgvector-3ECF8E?style=for-the-badge&labelColor=0D1117&logo=supabase&logoColor=white" alt="Supabase pgvector" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/CUAD_v1_(N%3D50)-96.0%25_Hit%406-2563EB?style=flat-square&labelColor=0D1117" alt="CUAD v1 N=50: 96.0% Hit@6" />
  <img src="https://img.shields.io/badge/Quote_Groundedness-94.0%25-2EA44F?style=flat-square&labelColor=0D1117" alt="Quote Groundedness: 94.0%" />
  <img src="https://img.shields.io/badge/Ingestion-9%2F9_Formats-2EA44F?style=flat-square&labelColor=0D1117" alt="Ingestion: 9 of 9 formats" />
  <img src="https://img.shields.io/badge/Status-Production_Ready-0A66C2?style=flat-square&labelColor=0D1117" alt="Status: Production Ready" />
  <img src="https://img.shields.io/badge/License-MIT-2EA44F?style=flat-square&labelColor=0D1117" alt="License: MIT" />
</p>

<p align="center">
  <a href="#-overview">Overview</a> &nbsp;·&nbsp;
  <a href="#-validation-summary">Validation</a> &nbsp;·&nbsp;
  <a href="#system-architecture">Architecture</a> &nbsp;·&nbsp;
  <a href="#-validation-evidence">Evidence</a> &nbsp;·&nbsp;
  <a href="./Proofs/README.md">Technical Proofs</a> &nbsp;·&nbsp;
  <a href="#system-prerequisites">Quickstart</a> &nbsp;·&nbsp;
  <a href="#-api-reference">API</a> &nbsp;·&nbsp;
  <a href="#limitations">Limitations</a>
</p>

<br />

<img src="./Proofs/figures/chapter-2/rendered/Figure-1-Overall-System-Design.svg" alt="AMALDA Stateless Three-Cloud System Architecture" width="94%" />

</div>

> [!NOTE]
> This repository contains the production AMALDA backend service, fully audited and deployed as a stateless Docker container on Render backed by Supabase Cloud (`PostgreSQL`, `pgvector`, and Private Object Storage). For full mathematical formulations, algorithms, source-code audits, and Scopus-ready charts, see the **[Technical Proofs & Empirical Evaluation Dossier](./Proofs/README.md)**.

---

## 📖 Table of Contents

<details open>
<summary><b>Documentation Index</b></summary>
<br />

1. [Overview](#-overview)
2. [Validation Summary](#-validation-summary)
3. [System Architecture](#system-architecture)
4. [Technology Stack](#technology-stack)
5. [Core Capabilities](#core-capabilities)
6. [Security, Hardening & Fault Tolerance](#-security-hardening--fault-tolerance)
7. [Validation Evidence](#-validation-evidence)
8. [System Prerequisites & Installation](#system-prerequisites)
9. [Configuration](#configuration)
10. [API Reference](#-api-reference)
11. [Limitations](#limitations)
12. [Project Status](#project-status)

</details>

---

## 📌 Overview

**AMALDA** is a stateless, multi-tenant Python backend engineered to extract, retrieve, analyze, and verify legal intelligence from commercial contracts. It unifies asynchronous multi-format document processing, **80/20 Weighted Clean RRF** hybrid retrieval over Supabase `pgvector`, a **5-node LangGraph** multi-agent reasoning core, bounded **2-pass NLI claim verification**, and an adaptive multi-provider LLM gateway.

Legal documents are long, dense, and sensitive to exact terminology. A production-grade legal AI system must retrieve operative provisions, ground every assertion in verbatim contract text, provide exact provenance citations, and calibrate confidence when claims remain unresolved.

> [!IMPORTANT]
> **Core Design Principle: Generation and Verification Are Strictly Decoupled.**  
> Upstream agent nodes (`clause_agent`, `risk_agent`, `judge_agent`) draft a structured **14-field `JudgeDecision`**. An isolated `verifier_agent` then audits `final_verdict` against source evidence (`context[:3000]`) for up to **2 passes** (`verification_attempts < 2`). Finally, `trust_gate_node` seals the payload—retaining the Judge's confidence on verified passes (`98.0%`) or calibrating `confidence_score = 50` with `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE` when unresolved (`2.0%`).

### 🧩 Architectural Challenges & Solutions

| | Engineering Challenge | AMALDA Architectural Resolution |
| :---: | :--- | :--- |
| 📄 | **Stateless Cloud Scale** | Zero local disk state on Render; raw binaries persist in Supabase Private Object Storage and are processed asynchronously via `db_queue.py` (`PENDING` $\to$ `COMPLETED`). |
| 🔎 | **Lexical vs. Semantic Retrieval Gaps** | Couples `gemini-embedding-001` (`768-dim`) cosine search in Supabase `pgvector` (`0.80`) with stop-word-filtered `BM25Okapi` (`0.20`) via Weighted Clean RRF ($k = 60$, Top-20 $\to$ Top-6). |
| 🧠 | **Generative Hallucinations** | Enforces a 5-node LangGraph pipeline (`Clause` $\to$ `Risk` $\to$ `Judge` $\to$ `Verifier` $\to$ `Trust Gate`) with bounded 2-pass critique injection (`28.0%` active self-correction on CUAD v1). |
| ⏱️ | **Upstream Rate Throttling (`HTTP 429`)** | `EnterpriseLLMGateway` enforces timed rate-limit cooldowns and automatic failover across Groq, Google Gemini, OpenRouter, and Cloudflare Workers AI (`50 / 50` zero-crash completion). |
| ♻️ | **Multi-Tenant Data Isolation** | Enforces strict `WHERE user_id = %s` tenant scoping across PostgreSQL tables, `pgvector` searches, private storage streams, and synchronized cascade deletions. |
| 🧾 | **Auditability & Provenance** | Every analysis returns a strict 14-field Pydantic v2 `JudgeDecision` containing verbatim `original_text`, `xai_analysis`, `safe_alternative` redlines, and `strategic_action_plan`. |

---

## ✅ Validation Summary

All retrieval and reasoning metrics below were benchmarked on **$N = 50$ distinct commercial contracts from the CUAD v1 dataset** (Hendrycks et al., NeurIPS 2021) across 14 high-risk clause categories.

<div align="center">

| | Evaluation Domain | Measured Result & Verification Status |
| :---: | :--- | :--- |
| 🔎 | **Weighted Clean RRF (`80/20`, $N = 50$)** | **96.0% Hit@6 (`48/50`)** · **90.0% Hit@3** · **0.7663 MRR@6** · Mean latency **$\approx 201.22\text{ ms}$** |
| 🧠 | **Multi-Agent Reasoning ($N = 50$)** | **94.0%** verbatim quote groundedness · **88.0%** peak CUAD GT recall (`+4.0%` vs. Single-LLM) |
| 🛡️ | **NLI Verifier & Trust Gate ($N = 50$)** | **28.0%** self-correction (`14/50`) · **98.0%** certified pass · **2.0%** Trust Gate warning (`1/50`) |
| ⚡ | **Enterprise LLM Gateway ($N = 50$)** | **100.0% (`50/50`)** completion across failover tiers · Median turn latency **24.91 s** (SSE streamed) |
| 📥 | **Multi-Format & OCR Ingress** | **9 / 9 (100.0%)** formats parsed · **4 / 4 (100.0%)** verbatim Tesseract OCR matches ($< 50$ chars/pg) |
| 🗄️ | **Database Connection Pool (25 threads)** | **25 / 25 (100.0%)** succeeded · Min `538.16 ms` · Mean `7,034.64 ms` · Max `9,535.37 ms` |
| 🔐 | **API Auth & Static Security** | **4 / 4 (100.0%)** auth matrix passed · Bandit static scan: **0 High / 0 Medium** issues |

</div>

> [!WARNING]
> These empirical benchmarks reflect controlled evaluations on $N = 50$ CUAD v1 contracts and targeted infrastructure stress suites. Review the [Limitations](#limitations) section and [Empirical Results](./Proofs/evaluation/empirical-results.md) before production deployment.

---

<a id="system-architecture"></a>
## 🏗️ System Architecture

### Architectural Topology

| Tier | Subsystem | Core Components | Operational Role |
| :---: | :--- | :--- | :--- |
| **01** | **Gateway & Ingress** | FastAPI (ASGI) · SlowAPI · Constant-Time Auth | Enforces `10 req/min` upload throttling, `X-API-Key` (`secrets.compare_digest`), and `user_id` scoping. |
| **02** | **Processing Pipeline** | `db_queue.py` · `ExtractorRegistry` · PyMuPDF · Tesseract | Asynchronous ingestion across 9 formats with $< 50$ chars/page @ `300 DPI` OCR fallback. |
| **03** | **Hybrid Retrieval Engine** | `gemini-embedding-001` · Supabase `pgvector` · `BM25Okapi` | $\approx 1,000$-char sliding windows ($\approx 200$ overlap); `80/20` Weighted Clean RRF ($k = 60$, Top-20 $\to$ Top-6). |
| **04** | **Multi-Agent Core** | 5-Node LangGraph `StateGraph` | Executes `clause_agent` $\to$ `risk_agent` $\to$ `judge_agent` $\to$ `verifier_agent` (max 2 passes) $\to$ `trust_gate_node`. |
| **05** | **Inference & Persistence** | `EnterpriseLLMGateway` · Supabase Cloud | 4-provider failover (Groq, Gemini, OpenRouter, CF AI) + Supabase PostgreSQL, `pgvector`, and Private Storage. |

### 🔄 Document Ingestion Flow

```mermaid
flowchart LR
    C([Client / Next.js BFF]) -->|X-API-Key + user_id| RL[SlowAPI Rate Limiter<br/>10 req/min]
    RL --> V[python-magic MIME<br/>+ OOXML ZIP Check]
    V -->|Raw Binary| ST[(Supabase Private<br/>Object Storage)]
    V -->|PENDING| Q[Background Worker<br/>db_queue.py]
    Q --> R{Extractor<br/>Registry}
    R -->|PDF| P[PyMuPDF fitz]
    R -->|DOCX / XLSX / PPTX| O[Office Extractors]
    R -->|PNG / JPG / TIFF / WEBP| OCR[Tesseract OCR<br/>300 DPI]
    P -->|< 50 chars/page| OCR
    P --> CH[Sliding Window Chunking<br/>~1,000 chars · ~200 overlap]
    O --> CH
    OCR --> CH
    CH --> E[gemini-embedding-001<br/>768-dim · Batch 50]
    E --> DB[(Supabase PostgreSQL<br/>pgvector document_chunks)]
    DB -->|COMPLETED| OK([Ready for Analysis])
```

### 🔍 Multi-Agent Analysis & Verification Flow

```mermaid
flowchart LR
    Q(["Query + history[-6:]"]) --> CR["Tenant-Scoped Search<br/>WHERE user_id = %s"]
    subgraph Weighted Clean RRF
        CR --> DN["pgvector Cosine<br/>Top-20 Pool · 0.80"]
        CR --> BM["Clean BM25Okapi<br/>Stop-Word Filtered · 0.20"]
        DN --> RRF["RRF k=60<br/>Top-6 Evidence"]
        BM --> RRF
    end
    RRF --> CA["1. clause_agent"]
    CA --> RA["2. risk_agent"]
    RA --> JA["3. judge_agent<br/>14-Field JudgeDecision"]
    JA --> VA{"4. verifier_agent<br/>NLI vs context[:3000]"}
    VA -->|"critique present & attempts < 2"| JA
    VA -->|"pass or attempts >= 2"| TG["5. trust_gate_node<br/>Calibrate Confidence"]
    TG --> SSE(["Unbuffered SSE Stream<br/>+ Audit Persistence"])
```

---

<a id="technology-stack"></a>
## 🛠️ Technology Stack

| Layer | Technology | Purpose & Implementation |
| :--- | :--- | :--- |
| 🌐 **Web Framework** | FastAPI `0.141.1` · Uvicorn `0.34.0` | Asynchronous ASGI runtime, versioned REST endpoints (`/api/v1`), and unbuffered SSE streaming. |
| 🚦 **Traffic Shaping** | SlowAPI `0.1.9` | Token-bucket ingress throttling (`10 req/min`) protecting upload endpoints. |
| 📑 **Document Extractors** | PyMuPDF · `python-docx` · `openpyxl` · `python-pptx` | Universal 9-format registry (`PDF`, `DOCX`, `XLSX`, `PPTX`, `TXT`, `PNG`, `JPG`, `TIFF`, `WEBP`). |
| 👁️ **OCR Engine** | Tesseract `5.3.x` · `pytesseract` | Automatic `300 DPI` rasterization and OCR fallback when PDF text density is $< 50$ chars/page. |
| 🧬 **Cloud Embeddings** | Google `gemini-embedding-001` | 768-dimensional dense embeddings via batched HTTP (`batch_size=50`); zero local ONNX RAM overhead. |
| 🗃️ **Vector & Relational DB** | Supabase PostgreSQL · `pgvector` | Managed PostgreSQL + `extensions.vector(768)` cosine (`<=>`) search with `user_id` tenant filtering. |
| 🔤 **Lexical & Hybrid Fusion** | `rank-bm25` (`BM25Okapi`) · Weighted Clean RRF | Stop-word-filtered lexical reranking fused `80/20` ($k = 60$) over the Top-20 `pgvector` candidate pool. |
| 🤖 **Agentic Core** | LangGraph · Pydantic v2 | Stateful 5-node cyclic graph with bounded 2-pass NLI verification and 14-field structured adjudication. |
| 🔀 **Provider Gateway** | `EnterpriseLLMGateway` | Automated failover and HTTP `429` cooldown routing across Groq, Gemini, OpenRouter, and Cloudflare AI. |
| ☁️ **Cloud Storage & Hosting** | Supabase Private Storage · Stateless Render Docker | Encrypted raw document binaries via `httpx` + ephemeral `python:3.12-slim` container (512 MB RAM). |
| 💾 **ORM & Migrations** | SQLAlchemy `2.0.38` · Alembic · `psycopg` | Pooled PostgreSQL ORM models, dual-tier conversation memory, and schema migrations. |

---

<a id="core-capabilities"></a>
## 💼 Core Capabilities

| Icon | Capability Domain | Architectural Implementation & Technical Specification |
| :---: | :--- | :--- |
| 📄 | **Stateless Cloud Persistence** | Raw binaries persist in Supabase Private Object Storage; relational metadata and vectors reside in Supabase PostgreSQL + `pgvector`. |
| 🗂️ | **9-Format Extraction & OCR** | Magic-byte MIME sniffing + OOXML ZIP validation routing 9 formats with automatic $< 50$ chars/page Tesseract OCR fallback. |
| 🔎 | **80/20 Weighted Clean RRF** | Fuses `pgvector` cosine similarity (`0.80`) with legal-stop-word-filtered `BM25Okapi` (`0.20`, $k = 60$) for `96.0%` Hit@6 recall. |
| ✔️ | **5-Node Verified Reasoning** | Decouples `clause_agent`, `risk_agent`, and `judge_agent` from an adversarial `verifier_agent` (max 2 passes) and `trust_gate_node`. |
| 🧾 | **14-Field XAI Provenance** | Enforces Pydantic v2 `JudgeDecision` outputs with verbatim `original_text`, `xai_analysis`, `safe_alternative` redlines, and `confidence_score`. |
| 🔀 | **4-Provider LLM Failover** | `EnterpriseLLMGateway` routes around HTTP `429` rate limits and provider outages with timed cooldowns (`100.0%` completion on $N = 50$). |
| 📡 | **Real-Time SSE Streaming** | Streams live LangGraph node transitions and the final structured verdict over `text/event-stream` (`POST /api/v1/analyze/stream`). |
| 🔒 | **Multi-Tenant Isolation** | Strict `user_id` scoping across every SQL query, `pgvector` search, binary download, and synchronized cascade delete. |

---

## 🔐 Security, Hardening & Fault Tolerance

| Security Domain | Architectural Mechanism | Enforcement Specification |
| :--- | :--- | :--- |
| 🔑 **API Authentication** | Constant-Time Token Check | Global `X-API-Key` validation via `secrets.compare_digest()` (`4/4` auth matrix passed). |
| 🚦 **Traffic Shaping** | SlowAPI Rate Limiting | Caps upload endpoints at `10 req/min` (`HTTP 429 Too Many Requests`). |
| 🛡️ **Ingestion Validation** | Magic-Byte MIME & ZIP Check | `python-magic` header sniffing and OOXML archive inspection prior to storage. |
| 🔒 **Tenant & Secret Isolation** | Server-Side BFF + `user_id` Scope | All API keys stay server-side; all DB/vector queries enforce `WHERE user_id = %s`. |
| ⏳ **Failover & Cooldowns** | `EnterpriseLLMGateway` | Timed `429` backoff and `3600 s` auth circuit breaker across 4 independent LLM providers. |
| 🔍 **Static Security Audit** | Bandit Static Analysis | **0 High** and **0 Medium** severity issues (`research_evidence/security/bandit_scan_results.txt`). |

---

## 🧪 Validation Evidence

### 📊 Figure 1: Retrieval Ablation Study ($N = 50$ CUAD v1)

| Retrieval Configuration | Hit@1 | Hit@3 | Hit@6 | MRR@6 | Mean Latency |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Dense-Only (`pgvector` Cosine `<=>`) | **72.0%** | **90.0%** | **96.0%** | **0.8187** | `196.66 ms` |
| Naive Hybrid RRF (`50/50`, raw `.split()`) | 44.0% | 82.0% | 96.0% | 0.6280 | `206.36 ms` |
| Weighted Clean RRF (`75/25` + Stop-Word Filter) | 62.0% | 88.0% | 96.0% | 0.7647 | $\approx 201.22\text{ ms}$ |
| **Weighted Clean RRF (`80/20` — Production)** | **62.0%** | **90.0%** | **96.0%** | **0.7663** | **$\approx 201.22\text{ ms}$** |

### 🧠 Figure 2: Multi-Agent Reasoning & Latency Ablation ($N = 50$ CUAD v1)

| Evaluation Metric | Mode 1: Single-LLM RAG | Mode 2: AMALDA (No Verifier) | Mode 3: AMALDA Full (+ Verifier & Gate) |
| :--- | ---: | ---: | ---: |
| **Verbatim Quote Groundedness** | **96.0%** | 94.0% | 94.0% |
| **CUAD Ground-Truth Recall** | 84.0% | **88.0%** | 82.0% |
| **Verifier Self-Correction Rate** | — | — | **28.0% (`14 / 50`)** |
| **Trust Gate Warning Flag Rate** | — | — | **2.0% (`1 / 50`, Contract #25)** |
| **Median Turn Latency** | **3.60 s** | 17.30 s | 24.91 s |
| **Mean Turn Latency (incl. Failover)** | 7.04 s | 34.38 s | 40.56 s |

### 📥 Figure 3: Format Compatibility & Database Pool Stress

- **Ingestion & OCR:** `9 / 9` formats (**100.0%**) parsed and chunked; `4 / 4` (**100.0%**) exact verbatim Tesseract OCR matches.
- **Database Pool Resilience:** `25 / 25` (**100.0%**) concurrent requests succeeded with zero drops (`Min: 538.16 ms`, `Mean: 7,034.64 ms`, `Max: 9,535.37 ms`).

---

<a id="system-prerequisites"></a>
## 🚀 System Prerequisites & Installation

| Component | Specification | Deployment Context |
| :--- | :--- | :--- |
| **Runtime Environment** | Python `3.12+` | Async ASGI runtime (FastAPI + Uvicorn) |
| **System OCR Engine** | Tesseract `5.x+` | Host-level binary for $< 50$ chars/page PDF fallback & image OCR |
| **Cloud Persistence** | Supabase Project | PostgreSQL with `pgvector` extension + Private Storage bucket |
| **Model Ingress** | API Keys | `GEMINI_API_KEY` (embeddings + fallback) + at least one LLM provider key |

```bash
# 1. Install system-level OCR dependencies (Debian/Ubuntu)
sudo apt update && sudo apt install -y tesseract-ocr libtesseract-dev libmagic1

# 2. Clone the repository
git clone https://github.com/OsmanAhmedKhan/amalda-backend.git
cd amalda-backend

# 3. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate

# 4. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 5. Configure environment variables
cp .env.example .env

# 6. Run database migrations
alembic upgrade head

# 7. Launch the server
uvicorn main:app --host 0.0.0.0 --port 8000
```

---

<a id="configuration"></a>
## ⚙️ Configuration

All operational secrets are read from the host environment at startup via Pydantic settings validation. **Never commit `.env` files to source control.**

| Service Domain | Environment Variable Key | Status / Role |
| :--- | :--- | :--- |
| 🔑 **API Ingress** | `API_KEY` | Required (Enforces `X-API-Key`) |
| 🗄️ **Supabase PostgreSQL & `pgvector`** | `DATABASE_URL` | Required (Pooled PostgreSQL + `pgvector`) |
| 📦 **Supabase Private Storage** | `SUPABASE_URL`<br/>`SUPABASE_SERVICE_ROLE_KEY`<br/>`SUPABASE_STORAGE_BUCKET` | Required (Private binary storage) |
| 🧬 **Embeddings & LLM Tier** | `GEMINI_API_KEY` | Required (`gemini-embedding-001` + LLM failover) |
| 🟢 **Primary LLM Tier** | `GROQ_API_KEY`<br/>`GROQ_API_KEY_2` | Recommended (High-throughput primary tier) |
| 🟠 **Distributed AI Tier** | `CLOUDFLARE_API_KEY`<br/>`CF_ACCOUNT_ID` | Optional (Hot Standby Failover) |
| 🟣 **Global Router Tier** | `OPENROUTER_API_KEY` | Optional (Hot Standby Failover) |

---

## 🔌 API Reference

Protected endpoints require `X-API-Key` authentication and tenant `user_id` scoping. Every request receives a unique `X-Request-ID` trace header.

| Method | Endpoint | Content-Type | Rate Limit | Operational Description | Auth |
| :---: | :--- | :--- | :---: | :--- | :---: |
| `POST` | `/api/v1/documents/upload` | `multipart/form-data` | `10 req/min` | Validates MIME/ZIP headers, uploads raw binary to Supabase Private Storage, and enqueues async extraction & `pgvector` indexing. | 🔑 |
| `GET` | `/api/v1/documents/` | `application/json` | Dynamic | Lists tenant-scoped documents and ingestion statuses (`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`). | 🔑 |
| `DELETE` | `/api/v1/documents/{id}` | `application/json` | Dynamic | Executes synchronized cascade deletion across PostgreSQL, `pgvector` chunks, and Supabase Private Storage. | 🔑 |
| `POST` | `/api/v1/analyze` | `application/json` | Dynamic | Runs the 5-node LangGraph pipeline and returns the verified 14-field `JudgeDecision`. | 🔑 |
| `POST` | `/api/v1/analyze/stream` | `text/event-stream` | Dynamic | Streams live LangGraph node statuses and final verified `JudgeDecision` via Server-Sent Events (SSE). | 🔑 |
| `GET` | `/health` | `application/json` | Uncapped | Non-blocking readiness probe for Render health checks. | Public |

---

<a id="limitations"></a>
## ⚠️ Limitations

> [!WARNING]
> AMALDA reports both strengths and measured trade-offs transparently. Review these operational boundaries before deployment:

- **Evaluation Corpus Scope:** Quantitative benchmarks reflect $N = 50$ CUAD v1 commercial contracts across 14 categories and do not guarantee uniform accuracy across arbitrary jurisdictions or non-commercial legal domains.
- **Rank-1 vs. Hybrid Trade-Off:** Dense-only `pgvector` retrieval achieved higher Hit@1 (`72.0%` vs. `62.0%`) on this corpus, while `80/20` Weighted Clean RRF matched dense-only at Hit@3 (`90.0%`) and Hit@6 (`96.0%`) while retaining exact lexical matching. Both missed `2 / 50` contracts (`4.0%`) at $K = 6$.
- **Verifier Conservatism Trade-Off:** Enabling the full 2-pass NLI Verifier reduced strict CUAD substring recall from `88.0%` (Mode 2) to `82.0%` (Mode 3) on 3 contracts due to conservative paraphrasing.
- **Latency & External Providers:** Multi-agent reasoning (`24.91 s` median, `40.56 s` mean incl. failover cooldowns) is slower than Single-LLM RAG (`3.60 s` median), mitigated in the UI via live SSE streaming. Chunk text and prompts are transmitted over HTTPS to external embedding and LLM APIs.
- **Human-in-the-Loop Requirement:** AMALDA is a legal analysis copilot and does not replace review by licensed legal counsel.

---

<a id="project-status"></a>
## 📍 Project Status

| Subsystem / Deliverable | Verification State |
| :--- | :--- |
| **Stateless Backend Engine (Render + Supabase)** | ✅ Complete & Deployed |
| **Empirical Evaluation ($N = 50$ CUAD v1)** | ✅ Verified (`benchmarks/results/`) |
| **Technical Proofs & Source Audits** | ✅ Complete ([`Proofs/README.md`](./Proofs/README.md)) |
| **Full-Stack Client Integration (Next.js 16)** | ✅ Complete |

> [!IMPORTANT]
> **Legal & Professional Disclaimer:** AMALDA is an advanced technical document analysis and information extraction engine designed exclusively to assist with document navigation and structural synthesis. AMALDA does not provide legal advice, counsel, or formal legal representation. The automated analyses, evidence citations, and risk evaluations generated by this system are strictly intended to augment, not substitute for, independent professional review by a licensed attorney.

---

### System Governance & Maintainers

| Maintainer | Engineering Role | Subsystem Ownership | Profile |
| :--- | :--- | :--- | :---: |
| **Osman Ahmed Khan** | Principal Systems Architect | Core Architecture, Multi-Agent Orchestration & Hybrid Retrieval Engine | [GitHub](https://github.com/OsmanAhmedKhan) |
| **Mohammed Khaja Pasha** | Backend Infrastructure Engineer | Persistence Layer, Asynchronous Work Queues & Ingress Security | [GitHub](https://github.com/khajubhai2005) |
| **Narla Gopikrishna** | Client Systems Architect | Edge Deployment, Component Architecture & Async State Synchronization | [GitHub](https://github.com/Gopi-13-svg) |

---

<div align="center">

<b>O S M A N &nbsp; A H M E D &nbsp; K H A N</b><br />
<sub>Software Development &nbsp;·&nbsp; Cloud Systems &nbsp;·&nbsp; AI & ML</sub>

<p align="center">
  <a href="https://osmankhan.pages.dev"><img src="https://img.shields.io/badge/PORTFOLIO-osmankhan.pages.dev-2563EB?style=for-the-badge&labelColor=0D1117&logo=cloudflare&logoColor=white" alt="Portfolio" /></a>
  <a href="https://github.com/OsmanAhmedKhan"><img src="https://img.shields.io/badge/GITHUB-OsmanAhmedKhan-24292F?style=for-the-badge&labelColor=0D1117&logo=github&logoColor=white" alt="GitHub" /></a>
  <a href="https://linkedin.com/in/osman-ahmedkhan"><img src="https://img.shields.io/badge/LINKEDIN-osman--ahmedkhan-0A66C2?style=for-the-badge&labelColor=0D1117&logo=linkedin&logoColor=white" alt="LinkedIn" /></a>
  <a href="https://ko-fi.com/osmanahmedkhan"><img src="https://img.shields.io/badge/KO--FI-SUPPORT_MY_WORK-FF5E5B?style=for-the-badge&labelColor=0D1117&logo=ko-fi&logoColor=white" alt="Ko-Fi" /></a>
</p>

<p align="center">
  <sub><a href="https://osmankhan.pages.dev">🌐 Portfolio</a> &nbsp;•&nbsp; <a href="https://linkedin.com/in/osman-ahmedkhan">💼 Experience</a> &nbsp;•&nbsp; <a href="mailto:osmanahkhan@gmail.com">✉️ Contact</a> &nbsp;•&nbsp; <a href="https://ko-fi.com/osmanahmedkhan">☕ Support</a></sub>
</p>

<p align="center">
  <a href="https://osmankhan.pages.dev"><img src="https://img.shields.io/badge/DESIGNED_%26_ENGINEERED_BY-OSMAN_AHMED_KHAN-0D1117?style=flat-square&labelColor=161B22&logo=github&logoColor=white" alt="Author" /></a>
  <img src="https://img.shields.io/badge/RIGHTS-ALL_RIGHTS_RESERVED-0D1117?style=flat-square&labelColor=161B22" alt="Rights" />
</p>

</div>
