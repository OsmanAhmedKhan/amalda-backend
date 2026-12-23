<div align="center">

<img src="https://amaldalegal.pages.dev/icon.svg" alt="AMALDA Legal" width="72" height="72" />

# AMALDA Backend

### Adaptive Multi-Agent Legal Document Analysis Engine

*Stateless Python 3.12 / FastAPI backend powering 9-format document ingestion, 80/20 Weighted Clean RRF hybrid retrieval over Supabase `pgvector`, 5-node LangGraph multi-agent reasoning, and bounded NLI claim verification.*

<p align="center">
  <a href="https://amaldalegal.pages.dev"><img src="https://img.shields.io/badge/Live_Workspace-amaldalegal.pages.dev-000000?style=for-the-badge&logo=cloudflare&logoColor=white" alt="Live Workspace" /></a>
  <a href="https://github.com/OsmanAhmedKhan/amalda-frontend"><img src="https://img.shields.io/badge/Frontend_Repo-amalda--frontend-24292F?style=for-the-badge&logo=github&logoColor=white" alt="Frontend Repository" /></a>
  <a href="https://amalda-backend.onrender.com/health"><img src="https://img.shields.io/badge/Health_Probe-Render_Live-008800?style=for-the-badge&logo=render&logoColor=white" alt="Health Probe" /></a>
  <a href="./Proofs/README.md"><img src="https://img.shields.io/badge/Technical_Proofs-CUAD_v1_Dossier-111111?style=for-the-badge&logo=readthedocs&logoColor=white" alt="Technical Proofs" /></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/FastAPI-0.141.1-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI 0.141.1" />
  <img src="https://img.shields.io/badge/LangGraph-5--Node_Core-0B0F19?style=flat-square" alt="LangGraph 5-Node Core" />
  <img src="https://img.shields.io/badge/Supabase-PostgreSQL_%2B_pgvector-3ECF8E?style=flat-square&logo=supabase&logoColor=black" alt="Supabase pgvector" />
  <img src="https://img.shields.io/badge/CUAD_v1_(N%3D50)-96.0%25_Hit%406-000000?style=flat-square" alt="CUAD v1 Hit@6" />
  <img src="https://img.shields.io/badge/Quote_Groundedness-94.0%25-000000?style=flat-square" alt="Quote Groundedness 94.0%" />
  <img src="https://img.shields.io/badge/Ingestion-9_of_9_Formats-000000?style=flat-square" alt="Ingestion 9 of 9 Formats" />
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-111111?style=flat-square" alt="License: MIT" /></a>
</p>

<p align="center">
  <a href="#1-project-overview">Overview</a> &nbsp;·&nbsp;
  <a href="#3-system-architecture--responsibility-boundaries">Architecture</a> &nbsp;·&nbsp;
  <a href="#6-empirical-validation-summary-cuad-v1-n50">Validation</a> &nbsp;·&nbsp;
  <a href="#8-security-hardening-rls--owasp-llm-guardrails">Security & RLS</a> &nbsp;·&nbsp;
  <a href="#9-api-reference">API Reference</a> &nbsp;·&nbsp;
  <a href="#10-environment-variables--configuration">Configuration</a> &nbsp;·&nbsp;
  <a href="#12-docker--render-deployment">Deployment</a> &nbsp;·&nbsp;
  <a href="#14-known-limitations--verification-boundaries">Limitations</a>
</p>

</div>

---

> [!NOTE]
> This repository contains the production **AMALDA Legal Backend (`amalda-backend`)**, maintained independently from the Next.js 16 / Cloudflare Workers web workspace ([`OsmanAhmedKhan/amalda-frontend`](https://github.com/OsmanAhmedKhan/amalda-frontend)). The backend owns multi-format document extraction, Tesseract OCR, Supabase PostgreSQL + `pgvector` indexing, **80/20 Weighted Clean RRF** hybrid retrieval, **5-node LangGraph** multi-agent adjudication, multi-provider LLM failover, and GDPR/DPDP account erasure. For full mathematical formulations, algorithms, source-code audits, and Scopus-ready charts, see the **[Technical Proofs & Empirical Evaluation Dossier](./Proofs/README.md)**.

---

## Table of Contents

<details open>
<summary><b>Expand / Collapse Comprehensive Engineering & Research Documentation Index (16 Sections)</b></summary>

<br />

1. [Project Overview](#1-project-overview)
2. [Architectural Challenges & Resolutions](#2-architectural-challenges--resolutions)
3. [System Architecture & Responsibility Boundaries](#3-system-architecture--responsibility-boundaries)
   - [3.1 High-Level Three-Cloud Topology](#31-high-level-three-cloud-topology)
   - [3.2 5-Node LangGraph Cyclic Adjudication Graph](#32-5-node-langgraph-cyclic-adjudication-graph)
   - [3.3 Five-Tier Architectural Breakdown](#33-five-tier-architectural-breakdown)
   - [3.4 Frontend vs. Backend Responsibility Matrix](#34-frontend-vs-backend-responsibility-matrix)
4. [Technology Stack](#4-technology-stack)
5. [Core Capabilities & Algorithmic Specifications](#5-core-capabilities--algorithmic-specifications)
   - [5.1 Stateless Cloud Persistence & Async Queue](#51-stateless-cloud-persistence--async-queue)
   - [5.2 9-Format Extraction Registry & 300 DPI OCR Fallback](#52-9-format-extraction-registry--300-dpi-ocr-fallback)
   - [5.3 80/20 Weighted Clean RRF Hybrid Retrieval Formulation](#53-8020-weighted-clean-rrf-hybrid-retrieval-formulation)
   - [5.4 5-Node Verified Reasoning & 14-Field XAI Provenance](#54-5-node-verified-reasoning--14-field-xai-provenance)
   - [5.5 Adaptive 4-Provider EnterpriseLLMGateway & SSE Streaming](#55-adaptive-4-provider-enterprisellmgateway--sse-streaming)
   - [5.6 Self-Service GDPR / DPDP Atomic Account Erasure](#56-self-service-gdpr--dpdp-atomic-account-erasure)
6. [Empirical Validation Summary (CUAD v1, N=50)](#6-empirical-validation-summary-cuad-v1-n50)
7. [Validation Evidence & Ablation Tables](#7-validation-evidence--ablation-tables)
   - [7.1 Retrieval Ablation Study ($N=50$ CUAD v1)](#71-retrieval-ablation-study-n50-cuad-v1)
   - [7.2 Multi-Agent Reasoning & Latency Ablation ($N=50$ CUAD v1)](#72-multi-agent-reasoning--latency-ablation-n50-cuad-v1)
   - [7.3 Ingestion, Concurrency & Security Benchmark Evidence](#73-ingestion-concurrency--security-benchmark-evidence)
8. [Security, Hardening, RLS & OWASP LLM Guardrails](#8-security-hardening-rls--owasp-llm-guardrails)
   - [8.1 Defense-in-Depth Control Matrix](#81-defense-in-depth-control-matrix)
   - [8.2 Supabase Row Level Security (RLS) Table Inventory](#82-supabase-row-level-security-rls-table-inventory)
9. [API Reference](#9-api-reference)
   - [9.1 Authentication & Authorization Headers](#91-authentication--authorization-headers)
   - [9.2 Complete Endpoint Inventory](#92-complete-endpoint-inventory)
   - [9.3 Reference Invocation Patterns](#93-reference-invocation-patterns)
10. [Environment Variables & Configuration](#10-environment-variables--configuration)
11. [System Prerequisites & Local Installation](#11-system-prerequisites--local-installation)
12. [Docker & Render Deployment](#12-docker--render-deployment)
13. [Verified Repository Structure](#13-verified-repository-structure)
14. [Known Limitations & Verification Boundaries](#14-known-limitations--verification-boundaries)
15. [Project Status & Legal Disclaimer](#15-project-status--legal-disclaimer)
16. [Contributing, License & System Governance](#16-contributing-license--system-governance)

</details>

---

<a id="1-project-overview"></a>

## 1. Project Overview

**AMALDA** (*Adaptive Multi-Agent Legal Document Analysis*) is a stateless, multi-tenant Python backend engineered to extract, retrieve, analyze, and verify legal intelligence from commercial contracts. It unifies asynchronous 9-format document ingestion, **80/20 Weighted Clean RRF** hybrid retrieval over Supabase `pgvector`, a **5-node LangGraph multi-agent reasoning core**, bounded 2-pass Natural Language Inference (NLI) claim verification, an adaptive **4-provider LLM gateway**, and enterprise-grade security isolation.

Commercial legal documents are structurally dense, span tens to hundreds of pages, and hinge on exact operative wording, carve-outs, and cross-referenced definitions. Standard single-prompt Retrieval-Augmented Generation (RAG) wrappers suffer from lexical-semantic retrieval mismatches, ungrounded hallucinations, single-provider `HTTP 429` outages, and susceptibility to indirect prompt injection embedded inside untrusted agreements. A production-grade legal intelligence engine must therefore retrieve operative provisions accurately, ground every assertion in verbatim contract text, provide exact page-level provenance citations, enforce strict tenant isolation at both application and database layers, and explicitly calibrate confidence whenever claims remain unresolved.

> [!IMPORTANT]
> **Core Architectural Invariant — Generation and Verification Are Strictly Decoupled:**  
> Upstream specialist agents (`clause_agent`, `risk_agent`, `judge_agent`) synthesize a strict 14-field Pydantic v2 `JudgeDecision`. An isolated adversarial `verifier_agent` subsequently audits `final_verdict` against source evidence (`context[:3000]`) across a bounded loop of up to **2 passes** (`verification_attempts < 2`). Finally, `trust_gate_node` seals the payload—retaining the Judge's confidence on verified passes (**98.0%**) or deterministically calibrating `confidence_score = 50` with `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE` whenever claims remain unresolved (**2.0%**).

### Canonical Service Endpoints & Repository References

| Reference | Endpoint / URL | Architectural Role |
| :--- | :--- | :--- |
| **Live Frontend Workspace** | [`https://amaldalegal.pages.dev`](https://amaldalegal.pages.dev) | Edge-deployed Next.js 16 workspace, public site, and BFF proxy tier |
| **Frontend Repository** | [`OsmanAhmedKhan/amalda-frontend`](https://github.com/OsmanAhmedKhan/amalda-frontend) | Next.js 16 / React 19 UI, Supabase SSR auth, native `jsPDF` vector export, and Cloudflare Workers config |
| **Backend Repository** | [`OsmanAhmedKhan/amalda-backend`](https://github.com/OsmanAhmedKhan/amalda-backend) | Stateless FastAPI + LangGraph + Supabase `pgvector` engine and CUAD v1 empirical proofs |
| **Backend Base URL** | [`https://amalda-backend.onrender.com`](https://amalda-backend.onrender.com) | Stateless Render Docker container (`512 MB RAM`) hosting `/api/v1` endpoints |
| **Backend Health Endpoint** | [`https://amalda-backend.onrender.com/health`](https://amalda-backend.onrender.com/health) | Non-blocking liveness probe for Render & UptimeRobot zero-downtime monitoring |
| **Technical Proofs Dossier** | [`./Proofs/README.md`](./Proofs/README.md) | Mathematical formulations, algorithms, source audits, and Scopus-ready figures |
| **OpenAPI / Swagger Docs** | Disabled in production (`404`) | Automatically enabled locally (`/docs`, `/redoc`, `/openapi.json`) when `ENVIRONMENT=development` |

---

<a id="2-architectural-challenges--resolutions"></a>

## 2. Architectural Challenges & Resolutions

| Engineering Challenge | Root Failure Mode in Naive Legal AI Systems | AMALDA Architectural Resolution |
| :--- | :--- | :--- |
| **Stateless Cloud Scale (`512 MB RAM`)** | Local ONNX embedding models and on-disk PDF caches trigger Out-of-Memory (OOM) crashes and data loss on ephemeral containers. | Zero local disk state on Render; raw binaries persist in **Supabase Private Object Storage**, embeddings run via cloud HTTP (`gemini-embedding-001`, `batch_size=50`), and jobs execute asynchronously via `db_queue.py` (`PENDING` $\rightarrow$ `COMPLETED`). |
| **Lexical vs. Semantic Retrieval Gaps** | Pure vector search can miss exact statutory/clause terms, whereas naive 50/50 lexical fusion degrades rank precision via legal stop-word noise. | Couples `gemini-embedding-001` (768-dim) cosine search in Supabase `pgvector` (`0.80`) with legal-stop-word-filtered `BM25Okapi` (`0.20`) via **Weighted Clean RRF** ($k=60$, Top-20 $\rightarrow$ Top-6) plus Parties/Governing Law anchor retrieval. |
| **Generative Hallucinations** | Unchecked single-pass LLMs invent clause exceptions, misstate liability caps, or emit non-verbatim quotes without self-audit. | Enforces a **5-node LangGraph pipeline** (`Clause` $\rightarrow$ `Risk` $\rightarrow$ `Judge` $\rightarrow$ `Verifier` $\rightarrow$ `Trust Gate`) with bounded 2-pass critique injection (**28.0%** active self-correction on CUAD v1). |
| **Upstream Rate Throttling (`HTTP 429`)** | Single-provider LLM clients fail mid-audit under free-tier burst quotas or regional inference outages. | **`EnterpriseLLMGateway`** enforces timed rate-limit cooldowns and automatic failover across **Groq, Google Gemini, OpenRouter, and Cloudflare Workers AI** (**50/50** zero-crash completion). |
| **Multi-Tenant Data Isolation** | Missing tenant predicates or unguarded storage paths risk cross-tenant document exposure or orphaned embeddings upon deletion. | Enforces strict `WHERE user_id = %s` tenant scoping across PostgreSQL tables, `pgvector` searches, private storage streams, **Supabase RLS (`auth.uid()`)** across all 10 tables, and synchronized cascade deletions. |
| **Prompt Injection & Credit Exhaustion** | Malicious contract clauses attempt to hijack agent system prompts; unbounded queries exhaust inference quotas. | Wraps retrieved contract text in explicit `<untrusted_document_evidence>` delimiters, enforces Pydantic payload limits (`2,500` chars, max `10` docs), PostgreSQL-backed daily AI quotas (`120/24h`), and strict execution timeouts (`120s`). |
| **Auditability & Provenance** | Free-form Markdown chat answers cannot be systematically audited, diffed, or exported into structured legal work product. | Every risk audit returns a strict **14-field Pydantic v2 `JudgeDecision`** containing verbatim `original_text`, `xai_analysis`, `safe_alternative` redlines, `confidence_score`, and `strategic_action_plan`. |

---

<a id="3-system-architecture--responsibility-boundaries"></a>

## 3. System Architecture & Responsibility Boundaries

<a id="31-high-level-three-cloud-topology"></a>

### 3.1 High-Level Three-Cloud Topology

AMALDA separates presentation, identity, persistence, and inference across three independently scalable cloud tiers:

```mermaid
flowchart LR
    Client["Browser / Mobile Client"] -->|HTTPS| CF["Cloudflare Workers<br/>amalda-frontend (Next.js 16 BFF)"]
    CF -->|Supabase SSR Auth| Auth["Supabase Auth<br/>JWT (ES256 / RS256)"]
    CF -->|X-API-Key + Bearer JWT| API["Render Docker Container<br/>amalda-backend (FastAPI)"]
    API -->|SQLAlchemy + RLS| PG["Supabase PostgreSQL<br/>+ pgvector (768-dim)"]
    API -->|Private Binary Streams| Storage["Supabase Private Storage"]
    API -->|Failover Gateway| LLM["4-Provider LLM Gateway<br/>Groq · Gemini · OpenRouter · CF AI"]
```

<a id="32-5-node-langgraph-cyclic-adjudication-graph"></a>

### 3.2 5-Node LangGraph Cyclic Adjudication Graph

Every legal query submitted to `POST /api/v1/analyze/` or `POST /api/v1/analyze/stream` traverses a deterministic 5-node `StateGraph` with a bounded NLI self-correction cycle:

```mermaid
flowchart TB
    Input["Hybrid Retrieval Context<br/>80/20 Weighted Clean RRF (Top-6)<br/>+ <untrusted_document_evidence> Framing"] --> N1["Node 1: clause_agent<br/>Extracts Operative Provisions & Verbatim Spans"]
    N1 --> N2["Node 2: risk_agent<br/>Evaluates Exposure, Impact, Likelihood & Redlines"]
    N2 --> N3["Node 3: judge_agent<br/>Synthesizes Strict 14-Field JudgeDecision (Pydantic v2)"]
    N3 --> N4["Node 4: verifier_agent<br/>Adversarial NLI Audit Against context[:3000]"]
    N4 -->|"Unsupported Claim &<br/>verification_attempts < 2<br/>(Critique Injection)"| N3
    N4 -->|"Verified Pass (98.0%) OR<br/>Max Passes Reached (2.0%)"| N5["Node 5: trust_gate_node<br/>Seals Payload · Retains Confidence OR<br/>Sets confidence_score=50 + Warning Flag"]
    N5 --> Output["Final Audited 14-Field JudgeDecision<br/>(REST JSON / SSE text/event-stream)"]
```

<a id="33-five-tier-architectural-breakdown"></a>

### 3.3 Five-Tier Architectural Breakdown

| Tier | Subsystem | Core Components | Operational Role |
| :---: | :--- | :--- | :--- |
| **01** | **Gateway & Ingress** | FastAPI (ASGI) · SlowAPI · Constant-Time Auth | Enforces `X-API-Key` (`hmac.compare_digest`), Supabase JWT verification (`ES256`/`RS256` + `exp`/`sub`/`iss`), per-account + `CF-Connecting-IP` rate limits, and exact-origin CORS. |
| **02** | **Processing Pipeline** | `db_queue.py` · `ExtractorRegistry` · PyMuPDF · Tesseract | Asynchronous ingestion across 9 formats with magic-byte/ZIP-bomb checks and `< 50` chars/page @ 300 DPI OCR fallback. |
| **03** | **Hybrid Retrieval Engine** | `gemini-embedding-001` · Supabase `pgvector` · `BM25Okapi` | $\approx 1,000$-char sliding windows ($\approx 200$ overlap); **80/20 Weighted Clean RRF** ($k=60$, Top-20 $\rightarrow$ Top-6) + Parties/Governing Law anchor retrieval. |
| **04** | **Multi-Agent Core** | 5-Node LangGraph `StateGraph` | Executes `clause_agent` $\rightarrow$ `risk_agent` $\rightarrow$ `judge_agent` $\rightarrow$ `verifier_agent` (max 2 passes) $\rightarrow$ `trust_gate_node`. |
| **05** | **Inference & Persistence** | `EnterpriseLLMGateway` · Supabase Cloud | 4-provider failover (Groq, Gemini, OpenRouter, CF AI) + Supabase PostgreSQL (RLS-locked), `pgvector`, and Private Storage. |

<a id="34-frontend-vs-backend-responsibility-matrix"></a>

### 3.4 Frontend vs. Backend Responsibility Matrix

| Responsibility Domain | Frontend (`amalda-frontend`) | Backend (`amalda-backend`) |
| :--- | :--- | :--- |
| **UI, Routing & Export** | Next.js 16 App Router, monochrome workspace, lazy PDF viewer, native `jsPDF` vector export | None (API-only stateless service) |
| **Authentication** | Supabase SSR OAuth/OTP UI, cookie management, `proxy.ts` edge guard | Verifies `X-API-Key`, Supabase JWT signature/issuer/expiry, and `ROOT_ADMIN_EMAIL` |
| **Document Parsing & OCR** | Client/Server-Action validation and upload dispatch | Magic-byte MIME/ZIP validation, 9-format extraction, 300 DPI Tesseract OCR |
| **Database & Vector Search** | Consumes `/api/v1/*` strictly via Server Actions & Edge proxies | Owns SQLAlchemy/Alembic schema, `pgvector` indexing, and 80/20 Weighted Clean RRF |
| **AI & Multi-Agent Core** | Consumes `/api/analyze/stream` SSE events and renders audit cards | Executes 5-node LangGraph graph, daily AI quotas, timeouts, and prompt-injection framing |
| **Data Erasure (GDPR/DPDP)** | Self-service Danger Zone UI in `/settings` | `DELETE /api/v1/account/me` atomic cascade purge across Storage, `pgvector`, SQL, and Auth |

---

<a id="4-technology-stack"></a>

## 4. Technology Stack

| Layer | Technology | Purpose & Implementation |
| :--- | :--- | :--- |
| **Web Framework** | FastAPI `0.141.1` · Uvicorn `0.34.0` | Asynchronous ASGI runtime, versioned REST endpoints (`/api/v1`), and unbuffered SSE streaming |
| **Auth & Cryptography** | `PyJWT` · `PyJWKClient` · `hmac` | Constant-time `X-API-Key` validation and Supabase JWKS (`ES256`/`RS256`) JWT verification |
| **Traffic Shaping** | SlowAPI `0.1.9` | Per-account (`sub`) + `CF-Connecting-IP` token-bucket throttling across upload, analysis, and account routes |
| **Document Extractors** | `PyMuPDF` · `python-docx` · `openpyxl` · `python-pptx` | Universal 9-format registry (PDF, DOCX, XLSX, PPTX, TXT, PNG, JPG, TIFF, WEBP) |
| **OCR Engine** | Tesseract `5.3.x` · `pytesseract` | Automatic 300 DPI rasterization and OCR fallback when PDF text density is `< 50` chars/page |
| **Cloud Embeddings** | Google `gemini-embedding-001` | 768-dimensional dense embeddings via batched HTTP (`batch_size=50`); zero local ONNX RAM overhead |
| **Vector & Relational DB** | Supabase PostgreSQL · `pgvector` | Managed PostgreSQL + `extensions.vector(768)` cosine (`<=>`) search with RLS and `user_id` filtering |
| **Lexical & Hybrid Fusion** | `rank-bm25` (`BM25Okapi`) · Weighted Clean RRF | Stop-word-filtered lexical reranking fused 80/20 ($k=60$) over the Top-20 `pgvector` candidate pool |
| **Agentic Core** | LangGraph · Pydantic v2 | Stateful 5-node cyclic graph with bounded 2-pass NLI verification and 14-field structured adjudication |
| **Provider Gateway** | `EnterpriseLLMGateway` | Automated failover and HTTP 429 cooldown routing across Groq, Gemini, OpenRouter, and Cloudflare AI |
| **Cloud Storage & Hosting** | Supabase Private Storage · Render Docker | Encrypted raw document binaries via `httpx` + ephemeral `python:3.12-slim` container (`512 MB RAM`) |
| **ORM & Migrations** | SQLAlchemy `2.0.38` · Alembic · `psycopg` | Pooled PostgreSQL ORM models, dual-tier conversation memory, and schema migrations |

---

<a id="5-core-capabilities--algorithmic-specifications"></a>

## 5. Core Capabilities & Algorithmic Specifications

<a id="51-stateless-cloud-persistence--async-queue"></a>

### 5.1 Stateless Cloud Persistence & Async Queue

- **Zero Local Disk Dependency:** Raw contract binaries persist exclusively in **Supabase Private Object Storage**; relational metadata, dual-tier conversation memory, and dense `768-dim` vectors reside in **Supabase PostgreSQL + `pgvector`**.
- **Resilient Background Worker (`db_queue.py`):** Uploaded files are validated synchronously and enqueued as database-backed ingestion tasks transitioning cleanly across `PENDING` $\rightarrow$ `PROCESSING` $\rightarrow$ `COMPLETED` (or `FAILED`), preventing HTTP request timeouts during large PDF or OCR extraction workloads.

<a id="52-9-format-extraction-registry--300-dpi-ocr-fallback"></a>

### 5.2 9-Format Extraction Registry & 300 DPI OCR Fallback

- **Ingress Defense:** Every uploaded payload undergoes `10 MB` bounded streaming reads, `libmagic` magic-byte MIME verification, and a `50 MB` OOXML decompressed ZIP-bomb ceiling before touching any parser.
- **Universal 9-Format Coverage:** Dedicated extractors handle `.pdf` (`PyMuPDF`), `.docx` (`python-docx`), `.xlsx` (`openpyxl`), `.pptx` (`python-pptx`), `.txt`, and raster images (`.png`, `.jpg`, `.tiff`, `.webp`).
- **Automatic Scanned-Document OCR:** Any PDF page whose native extracted text density falls below **`50` characters/page** is automatically rasterized at **300 DPI** and processed via **Tesseract 5.3.x** (`pytesseract`) to recover scanned clauses verbatim.

<a id="53-8020-weighted-clean-rrf-hybrid-retrieval-formulation"></a>

### 5.3 80/20 Weighted Clean RRF Hybrid Retrieval Formulation

Extracted contract text is segmented into overlapping sliding windows ($\approx 1,000$ characters with $\approx 200$-character overlap) and embedded via Google `gemini-embedding-001` (`768-dim`, `batch_size=50`). At query time, AMALDA retrieves the Top-20 tenant-scoped candidate chunks from Supabase `pgvector` via cosine distance (`<=>`), applies legal-stop-word-filtered `BM25Okapi` lexical scoring over the candidate pool, and computes the fused ranking via **80/20 Weighted Clean Reciprocal Rank Fusion** ($k = 60$):

$$\text{Score}_{\text{RRF}}(d) = \frac{0.80}{k + r_{\text{dense}}(d)} + \frac{0.20}{k + r_{\text{BM25}}(d)}, \qquad k = 60$$

where $r_{\text{dense}}(d) \in \{1, \dots, 20\}$ denotes the dense `pgvector` cosine rank and $r_{\text{BM25}}(d) \in \{1, \dots, 20\}$ denotes the stop-word-cleaned `BM25Okapi` lexical rank. The Top-6 fused passages are promoted into the multi-agent context window alongside dedicated **Parties & Governing Law anchor retrieval** for long agreements, achieving **96.0% Hit@6** and **90.0% Hit@3** recall on CUAD v1 ($N=50$).

<a id="54-5-node-verified-reasoning--14-field-xai-provenance"></a>

### 5.4 5-Node Verified Reasoning & 14-Field XAI Provenance

- **Decoupled Adversarial Verification:** `clause_agent`, `risk_agent`, and `judge_agent` operate strictly upstream of `verifier_agent` (max 2 passes) and `trust_gate_node`. If `verifier_agent` detects an unsupported factual assertion against `context[:3000]`, it injects a structured critique back into `judge_agent` for targeted revision (**28.0%** self-correction rate across $N=50$).
- **Deterministic Trust Gate Calibration:** If a claim passes verification, `trust_gate_node` preserves the Judge's confidence (**98.0%**). If an inconsistency persists after `verification_attempts == 2`, `trust_gate_node` enforces `confidence_score = 50` and attaches `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE` (**2.0%**).
- **14-Field Pydantic v2 Schema:** Every audit returns a strictly validated `JudgeDecision` carrying verbatim `original_text`, `xai_analysis`, `safe_alternative` redlines, `confidence_score`, and `strategic_action_plan`.

<a id="55-adaptive-4-provider-enterprisellmgateway--sse-streaming"></a>

### 5.5 Adaptive 4-Provider EnterpriseLLMGateway & SSE Streaming

- **Resilient Multi-Provider Routing:** `EnterpriseLLMGateway` tracks per-provider `HTTP 429` rate limits and transient outages using timed cooldown windows, seamlessly failing over across **Groq** (primary dual-key tier), **Google Gemini**, **OpenRouter**, and **Cloudflare Workers AI** (**50/50** uninterrupted benchmark completion).
- **Real-Time Unbuffered SSE (`POST /api/v1/analyze/stream`):** Emits live LangGraph node transition telemetry over `text/event-stream` as each specialist completes, culminating in the sealed 14-field `JudgeDecision`, masking multi-agent reasoning latency in the workspace UI.

<a id="56-self-service-gdpr--dpdp-atomic-account-erasure"></a>

### 5.6 Self-Service GDPR / DPDP Atomic Account Erasure

- **Synchronized Full-Stack Deletion:** `DELETE /api/v1/account/me` (throttled at `3 req/hour`) performs an atomic, user-initiated cascade erasure spanning all raw binaries in **Supabase Private Storage**, all dense chunks in **`pgvector`**, all relational records, chat threads, audit logs, and user preferences in **PostgreSQL**, and the user's identity in **Supabase Auth**.

---

<a id="6-empirical-validation-summary-cuad-v1-n50"></a>

## 6. Empirical Validation Summary (CUAD v1, N=50)

All retrieval and reasoning metrics below were benchmarked on **$N=50$ distinct commercial contracts** drawn from the **CUAD v1 dataset** (*Contract Understanding Atticus Dataset*, Hendrycks et al., NeurIPS 2021) spanning **14 high-risk clause categories**. Full raw outputs, evaluation scripts, and statistical proofs reside in [`benchmarks/`](./benchmarks) and [`Proofs/README.md`](./Proofs/README.md).

| Evaluation Domain | Measured Result & Verification Status |
| :--- | :--- |
| **Weighted Clean RRF (`80/20`, $N=50$)** | **96.0% Hit@6** (`48/50`) · **90.0% Hit@3** · **0.7663 MRR@6** · Mean latency $\approx 201.22\text{ ms}$ |
| **Multi-Agent Reasoning ($N=50$)** | **94.0%** verbatim quote groundedness · **88.0%** peak CUAD GT recall (`+4.0%` vs. Single-LLM) |
| **NLI Verifier & Trust Gate ($N=50$)** | **28.0%** self-correction (`14/50`) · **98.0%** certified pass · **2.0%** Trust Gate warning (`1/50`) |
| **Enterprise LLM Gateway ($N=50$)** | **100.0%** (`50/50`) completion across failover tiers · Median turn latency **24.91 s** (SSE streamed) |
| **Multi-Format & OCR Ingress** | **9 / 9 (100.0%)** formats parsed · **4 / 4 (100.0%)** verbatim Tesseract OCR matches (`< 50` chars/pg) |
| **Database Connection Pool (25 threads)** | **25 / 25 (100.0%)** succeeded · Min `538.16 ms` · Mean `7,034.64 ms` · Max `9,535.37 ms` |
| **API Auth & Static Security** | **4 / 4 (100.0%)** auth matrix passed · Bandit static scan: **0 High / 0 Medium** issues |

---

<a id="7-validation-evidence--ablation-tables"></a>

## 7. Validation Evidence & Ablation Tables

<a id="71-retrieval-ablation-study-n50-cuad-v1"></a>

### 7.1 Retrieval Ablation Study ($N=50$ CUAD v1)

| Retrieval Configuration | Hit@1 | Hit@3 | Hit@6 | MRR@6 | Mean Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Dense-Only (`pgvector` Cosine `<=>`)** | **72.0%** | **90.0%** | **96.0%** | **0.8187** | `196.66 ms` |
| **Naive Hybrid RRF (`50/50`, raw `.split()`)** | 44.0% | 82.0% | 96.0% | 0.6280 | `206.36 ms` |
| **Weighted Clean RRF (`75/25` + Stop-Word Filter)** | 62.0% | 88.0% | 96.0% | 0.7647 | $\approx 201.22\text{ ms}$ |
| **Weighted Clean RRF (`80/20` — Production)** | **62.0%** | **90.0%** | **96.0%** | **0.7663** | $\approx 201.22\text{ ms}$ |

**Key Ablation Takeaway:** Naive `50/50` lexical fusion using raw whitespace tokenization degraded Hit@1 sharply (`72.0%` $\rightarrow$ `44.0%`) and MRR@6 (`0.8187` $\rightarrow$ `0.6280`) due to high-frequency legal boilerplate tokens. Introducing legal stop-word filtering and calibrating weights to **80/20** recovered Hit@3 to parity with dense-only (`90.0%`), preserved **96.0% Hit@6** ceiling recall, raised MRR@6 by `+0.1383` over naive hybrid, and retained exact lexical sensitivity for defined contract identifiers.

<a id="72-multi-agent-reasoning--latency-ablation-n50-cuad-v1"></a>

### 7.2 Multi-Agent Reasoning & Latency Ablation ($N=50$ CUAD v1)

| Evaluation Metric | Mode 1: Single-LLM RAG | Mode 2: AMALDA (No Verifier) | Mode 3: AMALDA Full (+ Verifier & Gate) |
| :--- | :---: | :---: | :---: |
| **Verbatim Quote Groundedness** | 96.0% | 94.0% | **94.0%** |
| **CUAD Ground-Truth Recall** | 84.0% | **88.0%** | 82.0% |
| **Verifier Self-Correction Rate** | — | — | **28.0% (14 / 50)** |
| **Trust Gate Warning Flag Rate** | — | — | **2.0% (1 / 50, Contract #25)** |
| **Median Turn Latency** | `3.60 s` | `17.30 s` | `24.91 s` |
| **Mean Turn Latency (incl. Failover)** | `7.04 s` | `34.38 s` | `40.56 s` |

**Key Ablation Takeaway:** Decoupling clause extraction, risk analysis, and judicial synthesis (Mode 2) lifted strict CUAD Ground-Truth Recall by `+4.0%` over Single-LLM RAG (`84.0%` $\rightarrow$ `88.0%`). Enabling the bounded 2-pass NLI Verifier and Trust Gate (Mode 3) triggered active self-correction on **14 / 50 contracts (28.0%)** and deterministically flagged **Contract #25 (2.0%)** with `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE`, while introducing a documented conservatism trade-off (`88.0%` $\rightarrow$ `82.0%` strict substring recall across 3 contracts due to conservative paraphrasing).

<a id="73-ingestion-concurrency--security-benchmark-evidence"></a>

### 7.3 Ingestion, Concurrency & Security Benchmark Evidence

| Verification Suite | Test Scope | Verified Outcome | Artifact Location |
| :--- | :--- | :---: | :--- |
| **Multi-Format Parser Suite** | PDF, DOCX, XLSX, PPTX, TXT, PNG, JPG, TIFF, WEBP | **9 / 9 (100.0%)** | `benchmarks/` |
| **300 DPI OCR Fallback Suite** | Scanned PDFs (`< 50` chars/page threshold) | **4 / 4 (100.0%) Verbatim** | `benchmarks/` |
| **PostgreSQL Pool Stress Test** | 25 concurrent worker threads against pooled Supabase DB | **25 / 25 (100.0%)** (`538.16 ms` min / `7,034.64 ms` mean / `9,535.37 ms` max) | `research_evidence/` |
| **Authentication Boundary Matrix** | Missing key, invalid key, invalid JWT, valid dual credentials | **4 / 4 (100.0%)** | `research_evidence/` |
| **Bandit Static Security Scan** | Full Python backend static vulnerability audit | **0 High / 0 Medium** | `research_evidence/security/bandit_scan_results.txt` |

---

<a id="8-security-hardening-rls--owasp-llm-guardrails"></a>

## 8. Security, Hardening, RLS & OWASP LLM Guardrails

Hardened against the **OWASP Top 10 (2025)**, **OWASP Top 10 for LLM Applications (2025)**, and the **85-Point Pre-Launch Security Audit v2.0**:

<a id="81-defense-in-depth-control-matrix"></a>

### 8.1 Defense-in-Depth Control Matrix

| Security Domain | Architectural Mechanism | Enforcement Specification |
| :--- | :--- | :--- |
| **API Key & JWT Auth** | Constant-Time Key + JWKS JWT | Global `X-API-Key` via `hmac.compare_digest()` (zero hardcoded fallback in production); Supabase JWT (`ES256`/`RS256`) enforcing signature, `exp`, `sub`, `audience="authenticated"`, and issuer. |
| **Supabase Row Level Security** | PostgreSQL RLS (`auth.uid()`) | RLS enabled on all **10 tables**; all `anon` role grants explicitly revoked. |
| **Production Surface Lockdown** | Disabled OpenAPI + Protected Diagnostics | `/docs`, `/redoc`, and `/openapi.json` return `404` when `IS_PRODUCTION=True`; `/health/deep` requires `X-API-Key`. |
| **CORS & Response Headers** | Exact-Origin Allowlist + Middleware | Strict `ALLOWED_ORIGINS` (explicitly strips `*`), exact header allowlist, plus `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and `X-Request-ID`. |
| **Rate Limiting & AI Quotas** | Account + `CF-Connecting-IP` + DB Quota | SlowAPI buckets by authenticated JWT `sub` or trusted `CF-Connecting-IP`; PostgreSQL-backed daily AI query cap (`AMALDA_DAILY_AI_LIMIT`, default `120/24h`) and strict execution timeouts (`120s`). |
| **Prompt Injection Defense** | Untrusted-Evidence Framing | Retrieved contract chunks are wrapped in `<untrusted_document_evidence>` delimiters with explicit anti-override instructions; Pydantic `AnalysisQueryPayload` caps query length (`2,500` chars) and document list size (`10`). |
| **Upload & Error Hardening** | Magic-Byte + Zip-Bomb + Safe Errors | `10 MB` bounded reads, `50 MB` OOXML decompressed limit, magic-byte sniffing, and sanitized `500` error responses (zero stack traces leaked to clients). |
| **Static Security Audit** | Bandit Static Analysis | **0 High** and **0 Medium** severity issues (`research_evidence/security/bandit_scan_results.txt`). |

<a id="82-supabase-row-level-security-rls-table-inventory"></a>

### 8.2 Supabase Row Level Security (RLS) Table Inventory

PostgreSQL Row Level Security (`auth.uid()`) is active across all **10 tenant and operational tables**, with all `anon` privileges revoked:

1. `document_records` — Tenant document metadata, filenames, storage keys, and ingestion states
2. `document_chunks` — Sliding-window extracted contract text and `extensions.vector(768)` embeddings
3. `document_memories` — Persistent document-level contextual summaries
4. `conversation_threads` — Tenant-isolated multi-turn legal review sessions
5. `chat_messages` — Turn-by-turn user queries and assistant responses
6. `query_audits` — Persisted 14-field `JudgeDecision` audit records and daily AI quota telemetry
7. `analysis_jobs` — Asynchronous analysis execution tracking
8. `ingestion_jobs` — Document parsing and embedding job lifecycles
9. `work_units` — `db_queue.py` background worker queue units
10. `user_preferences` — Governing law presets, jurisdiction defaults, and risk sensitivity settings

---

<a id="9-api-reference"></a>

## 9. API Reference

<a id="91-authentication--authorization-headers"></a>

### 9.1 Authentication & Authorization Headers

| Scope | Required HTTP Headers | Enforcement Mechanism |
| :--- | :--- | :--- |
| **Public Liveness Probe** | None (`GET /health`) | Uncapped, non-blocking container readiness response |
| **Service Diagnostics** | `X-API-Key: <API_KEY>` | Constant-time `hmac.compare_digest()` check (`GET /health/deep`) |
| **Tenant Workspace Routes** | `X-API-Key: <API_KEY>` + `Authorization: Bearer <supabase_jwt>` | Verified JWKS signature (`ES256`/`RS256`), `exp`, `sub`, `aud="authenticated"`, and `iss` |
| **Root Admin Routes** | `X-API-Key: <API_KEY>` + `Authorization: Bearer <root_jwt>` | Verified JWT + exact `require_root_admin` match against `ROOT_ADMIN_EMAIL` |

<a id="92-complete-endpoint-inventory"></a>

### 9.2 Complete Endpoint Inventory

All `/api/v1/*` endpoints require `X-API-Key`. Tenant endpoints additionally require `Authorization: Bearer <supabase_jwt>`, and `/api/v1/admin/*` endpoints enforce `ROOT_ADMIN_EMAIL`.

| Method | Endpoint | Content-Type | Rate Limit | Operational Description | Auth |
| :---: | :--- | :--- | :---: | :--- | :---: |
| `POST` | `/api/v1/documents/upload` | `multipart/form-data` | `10 req/min` | Validates MIME/ZIP headers, uploads raw binary to Supabase Private Storage, and enqueues async extraction & `pgvector` indexing. | Key + JWT |
| `GET` | `/api/v1/documents/` | `application/json` | Dynamic | Lists paginated, tenant-scoped documents and ingestion statuses (`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`). | Key + JWT |
| `GET` | `/api/v1/documents/{filename}/download` | Binary stream | Dynamic | Streams tenant-owned original file bytes with `nosniff` and `no-store`. | Key + JWT |
| `GET` | `/api/v1/documents/{filename}/chunks` | `application/json` | Dynamic | Returns extracted page-level text chunks for mobile/legacy fallback readers. | Key + JWT |
| `DELETE` | `/api/v1/documents/{filename}` | `application/json` | Dynamic | Executes synchronized cascade deletion across PostgreSQL, `pgvector` chunks, and Supabase Private Storage. | Key + JWT |
| `POST` | `/api/v1/analyze/` | `application/json` | `10 req/min` + Daily Quota | Runs the 5-node LangGraph pipeline and returns the verified 14-field `JudgeDecision`. | Key + JWT |
| `POST` | `/api/v1/analyze/stream` | `text/event-stream` | `10 req/min` + Daily Quota | Streams live LangGraph node statuses and final verified `JudgeDecision` via SSE. | Key + JWT |
| `GET` | `/api/v1/analyze/history` | `application/json` | Dynamic | Restores persistent conversation threads and audit cards for a document. | Key + JWT |
| `DELETE` | `/api/v1/account/me` | `application/json` | `3 req/hour` | Self-service GDPR/DPDP account erasure across Storage, `pgvector`, SQL, and Supabase Auth. | Key + JWT |
| `GET`/`DELETE` | `/api/v1/admin/*` | `application/json` | Dynamic | Root administrator telemetry, document inspection, and hard-delete cascade endpoints. | Key + Root JWT |
| `GET` | `/health` | `application/json` | Uncapped | Non-blocking liveness probe for Render and UptimeRobot. | Public |
| `GET` | `/health/deep` | `application/json` | Dynamic | Deep SQL + Vector DB diagnostic check. | Key |

<a id="93-reference-invocation-patterns"></a>

### 9.3 Reference Invocation Patterns

```bash
# 1. Public liveness probe
curl -s [https://amalda-backend.onrender.com/health](https://amalda-backend.onrender.com/health)

# 2. Protected deep SQL + pgvector diagnostic check
curl -s [https://amalda-backend.onrender.com/health/deep](https://amalda-backend.onrender.com/health/deep) \
  -H "X-API-Key: $API_KEY"

# 3. Upload a commercial contract for asynchronous extraction & pgvector indexing
curl -X POST [https://amalda-backend.onrender.com/api/v1/documents/upload](https://amalda-backend.onrender.com/api/v1/documents/upload) \
  -H "X-API-Key: $API_KEY" \
  -H "Authorization: Bearer $SUPABASE_JWT" \
  -F "file=@mutual-nda.pdf"

# 4. Stream real-time 5-node LangGraph adjudication via Server-Sent Events (SSE)
curl -N -X POST [https://amalda-backend.onrender.com/api/v1/analyze/stream](https://amalda-backend.onrender.com/api/v1/analyze/stream) \
  -H "X-API-Key: $API_KEY" \
  -H "Authorization: Bearer $SUPABASE_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Identify uncapped indemnification or unilateral termination clauses.",
    "filenames": ["mutual-nda.pdf"]
  }'
```

---

<a id="10-environment-variables--configuration"></a>

## 10. Environment Variables & Configuration

All secrets are loaded from the host environment at startup via Pydantic settings (`app/core/config.py`). Never commit `.env` files to source control.

| Service Domain | Environment Variable | Required | Purpose |
| :--- | :--- | :---: | :--- |
| **Runtime Mode** | `ENVIRONMENT` | Recommended | Set to `production` on Render (disables `/docs`, enforces strict CORS & API key) |
| **API Ingress** | `API_KEY` | **Yes** | Server-to-server `X-API-Key` secret matching frontend `AMALDA_BACKEND_API_KEY` |
| **CORS Allowlist** | `ALLOWED_ORIGINS` | Recommended | Comma-separated exact origins (e.g., `https://amaldalegal.pages.dev`) |
| **Root Admin** | `ROOT_ADMIN_EMAIL` | Recommended | Authorized root administrator email for `/api/v1/admin/*` |
| **AI Guardrails** | `AMALDA_DAILY_AI_LIMIT`, `AMALDA_AI_TIMEOUT_SECONDS` | Optional | Per-user 24h AI query quota (default `120`) and execution timeout (default `120s`) |
| **Supabase DB** | `DATABASE_URL` | **Yes** | Pooled Supabase PostgreSQL + `pgvector` connection string |
| **Supabase Storage & Auth** | `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `SUPABASE_STORAGE_BUCKET` | **Yes** | Private binary storage, JWKS issuer validation, and Auth Admin API |
| **Embeddings & LLM** | `GEMINI_API_KEY` | **Yes** | `gemini-embedding-001` embeddings + LLM failover tier |
| **Primary LLM Tier** | `GROQ_API_KEY`, `GROQ_API_KEY_2` | Recommended | High-throughput primary LLM inference tier |
| **Standby LLM Tiers** | `OPENROUTER_API_KEY`, `CLOUDFLARE_API_KEY`, `CF_ACCOUNT_ID` | Optional | Hot-standby failover providers |

### Reference `.env` Configuration Template

```env
# Runtime Mode & Security Controls
ENVIRONMENT="development"
API_KEY="<high-entropy-shared-secret-matching-AMALDA_BACKEND_API_KEY>"
ALLOWED_ORIGINS="http://localhost:3000,[https://amaldalegal.pages.dev](https://amaldalegal.pages.dev)"
ROOT_ADMIN_EMAIL="admin@example.com"

# AI Quota & Timeout Guardrails
AMALDA_DAILY_AI_LIMIT="120"
AMALDA_AI_TIMEOUT_SECONDS="120"

# Supabase PostgreSQL (pgvector), Auth & Private Storage
DATABASE_URL="postgresql+psycopg://<user>:<password>@<host>:6543/postgres"
SUPABASE_URL="https://<your-project>.supabase.co"
SUPABASE_SECRET_KEY="<supabase-service-secret-key>"
SUPABASE_STORAGE_BUCKET="<private-storage-bucket-name>"

# Embeddings & 4-Provider EnterpriseLLMGateway Keys
GEMINI_API_KEY="<google-gemini-api-key>"
GROQ_API_KEY="<groq-primary-api-key>"
GROQ_API_KEY_2="<groq-secondary-api-key>"
OPENROUTER_API_KEY="<openrouter-standby-api-key>"
CLOUDFLARE_API_KEY="<cloudflare-workers-ai-api-key>"
CF_ACCOUNT_ID="<cloudflare-account-id>"
```

---

<a id="11-system-prerequisites--local-installation"></a>

## 11. System Prerequisites & Local Installation

| Component | Specification | Deployment Context |
| :--- | :--- | :--- |
| **Runtime Environment** | Python `3.12+` | Async ASGI runtime (FastAPI + Uvicorn) |
| **System OCR Engine** | Tesseract `5.x+` & `libmagic1` | Host-level binaries for `< 50` chars/page PDF fallback & MIME sniffing |
| **Cloud Persistence** | Supabase Project | PostgreSQL with `pgvector` extension + Private Storage bucket |
| **Model Ingress** | API Keys | `GEMINI_API_KEY` + at least one primary LLM provider key |

### Local Development Setup

```bash
# 1. Install system-level OCR & MIME dependencies (Debian/Ubuntu)
sudo apt update && sudo apt install -y tesseract-ocr libtesseract-dev libmagic1

# 2. Clone the repository
git clone [https://github.com/OsmanAhmedKhan/amalda-backend.git](https://github.com/OsmanAhmedKhan/amalda-backend.git)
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

# 7. Launch the server (set ENVIRONMENT=development in .env to enable /docs locally)
uvicorn main:app --host 0.0.0.0 --port 8000
```

---

<a id="12-docker--render-deployment"></a>

## 12. Docker & Render Deployment

The backend is deployed as a stateless Docker container on **Render** (`render.yaml` / `Dockerfile`) engineered specifically for a **`512 MB RAM`** footprint with zero local disk persistence:

- **Container Base & System Binaries:** Built on `python:3.12-slim` with `tesseract-ocr` and `libmagic1` preinstalled in the image layer.
- **Zero-Downtime Health Monitoring:** Render continuously polls `GET /health` to verify non-blocking worker readiness prior to routing traffic.
- **Automatic Production Lockdown:** Render injects `RENDER=true` (paired with `ENVIRONMENT=production`), automatically disabling `/docs`, `/redoc`, and `/openapi.json`, disallowing wildcard CORS (`*`), enforcing zero hardcoded fallback keys, and locking exact-origin CORS to `https://amaldalegal.pages.dev`.
- **Supabase Keep-Alive Automation:** `.github/workflows` executes `supabase_keep_alive.py` on a recurring schedule to prevent free-tier Supabase database hibernation.

### Local Container Verification

```bash
# Build the stateless production Docker image locally
docker build -t amalda-backend:latest .

# Run locally with your .env file exposed on port 8000
docker run --rm --env-file .env -p 8000:8000 amalda-backend:latest
```

---

<a id="13-verified-repository-structure"></a>

## 13. Verified Repository Structure

```text
amalda-backend/
├── .github/workflows/          # Automated Supabase keep-alive workflow
├── Proofs/                     # Mathematical formulations, diagrams & empirical evaluation dossier
├── alembic/                    # SQLAlchemy/Alembic database migrations
├── app/
│   ├── agents/                 # 5-node LangGraph StateGraph (clause, risk, judge, verifier, trust_gate)
│   ├── api/v1/
│   │   ├── api_router.py       # Global X-API-Key secured v1 router
│   │   └── endpoints/          # Versioned REST & SSE endpoint modules (4 items)
│   ├── core/
│   │   ├── config.py           # Pydantic settings
│   │   ├── security.py         # Constant-time X-API-Key, JWKS JWT verification, require_root_admin
│   │   ├── rate_limit.py       # Per-account (sub) + CF-Connecting-IP SlowAPI limiter
│   │   ├── legal_presets.py    # Jurisdiction & review-style normalization
│   │   └── supabase_client.py  # Private Storage & Auth Admin API client
│   ├── db/
│   │   ├── models.py           # Multi-tenant SQLAlchemy ORM models
│   │   └── session.py          # Pooled PostgreSQL session factory
│   ├── parsers/                # 9-format extractor registry + 300 DPI Tesseract OCR
│   ├── retrieval/              # Supabase pgvector + BM25Okapi 80/20 Weighted Clean RRF
│   ├── schemas/                # Strict Pydantic v2 request/response models
│   ├── services/               # Dual-tier conversation memory & EnterpriseLLMGateway
│   └── workers/                # Resilient async db_queue.py ingestion worker
├── benchmarks/                 # CUAD v1 (N=50) evaluation scripts & results
├── research_evidence/          # Bandit static security scan & stress test logs
├── main.py                     # FastAPI entrypoint, lifespan, CORS, security headers, health probes
├── Dockerfile                  # Stateless python:3.12-slim container with Tesseract & libmagic
├── render.yaml                 # Render service blueprint
└── requirements.txt            # Python dependencies
```

---

<a id="14-known-limitations--verification-boundaries"></a>

## 14. Known Limitations & Verification Boundaries

> [!WARNING]
> AMALDA reports both architectural strengths and measured empirical trade-offs transparently. Review these operational boundaries carefully before production or research adoption:

- **Evaluation Corpus Scope:** Quantitative benchmarks reflect **N=50 CUAD v1** commercial contracts across 14 categories and do not guarantee uniform accuracy across arbitrary jurisdictions, non-English contracts, statutory filings, or non-commercial legal domains.
- **Rank-1 vs. Hybrid Retrieval Trade-Off:** Dense-only `pgvector` retrieval achieved higher Hit@1 (**72.0%** vs. **62.0%**) and MRR@6 (**0.8187** vs. **0.7663**) on this corpus, while **80/20 Weighted Clean RRF** matched dense-only at Hit@3 (**90.0%**) and Hit@6 (**96.0%**) while preserving exact lexical matching. Both configurations missed 2/50 contracts (**4.0%**) at K=6.
- **Verifier Conservatism Trade-Off:** Enabling the full bounded 2-pass NLI Verifier reduced strict CUAD ground-truth substring recall from **88.0%** (Mode 2) to **82.0%** (Mode 3) across 3 contracts due to conservative paraphrasing during critique-driven revisions.
- **Latency & External Inference Providers:** Multi-agent reasoning (`24.91 s` median, `40.56 s` mean including failover cooldowns) is substantially slower than Single-LLM RAG (`3.60 s` median), mitigated at the presentation layer via real-time SSE streaming. Chunk text and prompts are transmitted over HTTPS to external embedding (`gemini-embedding-001`) and LLM failover APIs.
- **Human-in-the-Loop Requirement:** AMALDA is an assistive legal analysis copilot and does not substitute for independent review by qualified, licensed legal counsel.

---

<a id="15-project-status--legal-disclaimer"></a>

## 15. Project Status & Legal Disclaimer

| Subsystem / Deliverable | Verification State |
| :--- | :---: |
| **Stateless Backend Engine (Render + Supabase)** | ✅ Complete & Deployed |
| **Phase 1–3 Enterprise Security, RLS & GDPR Erasure** | ✅ Complete & Deployed |
| **Empirical Evaluation ($N=50$ CUAD v1)** | ✅ Verified (`benchmarks/results/`) |
| **Technical Proofs & Source Audits** | ✅ Complete (`Proofs/README.md`) |
| **Full-Stack Client Integration (`amalda-frontend`)** | ✅ Complete & Live (`amaldalegal.pages.dev`) |

> [!IMPORTANT]
> **Legal & Professional Disclaimer:**  
> AMALDA is an advanced technical document analysis and information extraction engine designed exclusively to assist with document navigation and structural synthesis. AMALDA does not provide legal advice, counsel, or formal legal representation. The automated analyses, evidence citations, and risk evaluations generated by this system are strictly intended to augment—not substitute for—independent professional review by a licensed attorney. See [`DISCLAIMER.md`](./DISCLAIMER.md) for the complete limitation of liability.

---

<a id="16-contributing-license--system-governance"></a>

## 16. Contributing, License & System Governance

- **Contributing:** Review [`CONTRIBUTING.md`](./CONTRIBUTING.md) prior to submitting a Pull Request.
- **Security Policy:** See [`SECURITY.md`](./SECURITY.md) or [`https://amaldalegal.pages.dev/.well-known/security.txt`](https://amaldalegal.pages.dev/.well-known/security.txt).
- **License:** Distributed under the **[MIT License](./LICENSE)** (aligned with `amalda-frontend`).
- **Related Repository:** Frontend Workspace — [`https://github.com/OsmanAhmedKhan/amalda-frontend`](https://github.com/OsmanAhmedKhan/amalda-frontend)

### System Governance & Core Maintainers

| Maintainer | Engineering Title | Primary Governance Domain | GitHub | LinkedIn |
| :--- | :--- | :--- | :---: | :---: |
| **Osman Ahmed Khan** | Principal Systems Architect & Engineering Lead | Core Architecture, Multi-Agent Orchestration, Hybrid Retrieval Engine & Release Governance | [@OsmanAhmedKhan](https://github.com/OsmanAhmedKhan) | [LinkedIn](https://www.linkedin.com/in/osman-ahmedkhan) |
| **Mohammed Khaja Pasha** | Backend Infrastructure Engineer | Persistence Layer, Asynchronous Work Queues, Supabase RLS & Ingress Security | [@khajubhai2005](https://github.com/khajubhai2005) | [LinkedIn](https://www.linkedin.com/in/mohammed-khaja-pasha-78762528b/) |
| **Narla Gopikrishna** | Client Systems Architect | Frontend BFF Alignment, Edge Deployment, Component Architecture & Async State Synchronization | [@Gopi-13-svg](https://github.com/Gopi-13-svg) | [LinkedIn](https://www.linkedin.com/in/narla-gopikrishna-5b760738a/) |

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