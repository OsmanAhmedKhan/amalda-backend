# System Architecture Overview

* **Platform:** AMALDA (Adaptive Multi-Agent Legal Document Analysis using RAG and XAI)
* **Classification:** Multi-Tenant Cloud-Native AI Platform
* **Target Domain:** Legal Technology, Automated Contract Review, and Compliance Auditing

---

## 1. Architectural Philosophy and Design Principles

AMALDA is designed to address four practical failure modes of conventional single-prompt RAG systems in legal contract review:

1. **Task Decomposition for Higher Clause Recall:** Passing raw contract chunks to a single monolithic LLM prompt can cause missed obligations or conflated terms. AMALDA separates clause extraction, risk assessment, and structured legal judgment into discrete **LangGraph** agent nodes—empirically improving CUAD v1 ground-truth clause recall from **84.0% to 88.0%** (Mode 2 vs. Single-LLM baseline across $N = 50$ contracts).
2. **Adversarial Entailment Verification & Confidence Calibration:** A dedicated `Verifier Agent` audits candidate verdicts against the retrieved context, triggering targeted Judge rewrites (`28.0%` self-correction rate across $N = 50$ contracts). If verification does not converge within 2 Judge passes, the `Trust Gate` flags the output and calibrates `confidence_score` down to `50`.
3. **Multi-Provider Inference Resilience:** Rather than depending on a single LLM API susceptible to rate limits or outages, `EnterpriseLLMGateway` provides automated multi-provider failover and cooldown routing across **Groq**, **Google Gemini**, **OpenRouter**, and **Cloudflare Workers AI**—achieving **100% completion (`50 / 50` contracts)** under free-tier throttling.
4. **Stateless, Multi-Tenant Cloud Persistence:** All relational metadata, 768-dimensional vector embeddings (`document_chunks`), dual-tier conversation memory, and raw document binaries are persisted in **Supabase** and scoped per `user_id`, allowing backend containers on Render to remain stateless with zero local disk dependencies.

---

## 2. Seven-Tier Architecture Decomposition

```text
┌────────────────────────────────────────────────────────────────────────┐
│                   TIER 1: PRESENTATION & WORKSPACE                     │
│        Cloudflare Pages | Next.js 16 (App Router) | React 19           │
│      TailwindCSS v4 | react-pdf Viewer | TanStack React Query          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTPS / SSE Stream (Supabase JWT)
┌───────────────────────────────────▼────────────────────────────────────┐
│                  TIER 2: API GATEWAY & ORCHESTRATION                   │
│        FastAPI 0.141.1 (Python 3.12) | Uvicorn ASGI | Render           │
│     SlowAPI Rate Limiting | X-API-Key & Multi-Tenant user_id Auth      │
└───────────────┬───────────────────────────────────┬────────────────────┘
                │                                   │
┌───────────────▼─────────────────┐ ┌───────────────▼────────────────────┐
│   TIER 3: DOCUMENT PROCESSING   │ │      TIER 4: VECTOR RETRIEVAL      │
│ PyMuPDF (fitz) | Tesseract OCR  │ │ Supabase pgvector (768-dim Cosine) │
│ Multi-Format Extractor Registry │ │ Gemini gemini-embedding-001 (HTTP) │
│ SHA-256 Deduplication & Queue   │ │ Weighted Clean RRF (80/20 + BM25)  │
└───────────────┬─────────────────┘ └───────────────┬────────────────────┘
                │                                   │
┌───────────────▼───────────────────────────────────▼────────────────────┐
│               TIER 5: STATEFUL MULTI-AGENT REASONING                   │
│                    LangGraph StateGraph Engine                         │
│  [Clause Agent] ➔ [Risk Agent] ➔ [Judge Agent] ➔ [Verifier Agent]      │
│                           ▲           │                                │
│                  Reflection Retry     ▼                                │
│                  (Max 2 Passes) [Trust Gate & Confidence]              │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Failover Invocations
┌───────────────────────────────────▼────────────────────────────────────┐
│               TIER 6: ENTERPRISE INFERENCE GATEWAY                     │
│   Groq (Primary/Secondary) | Google Gemini | OpenRouter | Cloudflare   │
│    Cooldown Routing | Multi-Provider Failover | Pydantic Validation    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ State Persistence
┌───────────────────────────────────▼────────────────────────────────────┐
│                    TIER 7: CLUSTER PERSISTENCE                         │
│   Supabase PostgreSQL: Relational Tables + document_chunks (pgvector)  │
│   Supabase Private Storage: Raw Document Bytes (Authenticated HTTP)    │
│   Dual-Tier Persistent Memory: Thread History + Cross-Turn Context     │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Detailed Tier Breakdown

### 1. Tier 1 — Presentation & Workspace (Cloudflare Pages)
* Built with Next.js 16 (App Router), TypeScript, React 19, and TailwindCSS v4.
* Delivers a split-pane legal workspace with an in-browser PDF viewer (`react-pdf`), real-time SSE agent progress streaming, and server-state caching via `@tanstack/react-query`.
* Uses Next.js Server Actions and route handlers as a Backend-for-Frontend (BFF) shield so backend credentials never reach client-side JavaScript.

### 2. Tier 2 — API Gateway & Application Server (Render — Stateless Docker)
* Asynchronous FastAPI server running on Python 3.12 with Uvicorn.
* Enforces constant-time `X-API-Key` validation (`secrets.compare_digest`), per-tenant `user_id` isolation, and SlowAPI rate limiting.

### 3. Tier 3 — Document Ingestion & Feature Extraction
* Supports 9 document formats (`PDF`, `DOCX`, `XLSX`, `PPTX`, `TXT`, `PNG`, `JPG`, `TIFF`, `WEBP`) with `100.0%` verified extraction success.
* Automatically falls back to Tesseract OCR when native PDF text density is $< 50$ characters per page (`100.0%` verbatim match across 4 OCR test cases).
* Computes SHA-256 file hashes for idempotent deduplication before persisting and chunking ($\approx 1,000$ chars, $\approx 200$-char overlap).

### 4. Tier 4 — Semantic Retrieval & Weighted Clean RRF Engine
* Generates 768-dimensional dense embeddings via Google's `gemini-embedding-001` API (`batch_size = 50`) and stores them in Supabase PostgreSQL `pgvector` (`document_chunks`, cosine distance `<=>`).
* Reranks the top-20 `pgvector` candidate pool using Weighted Clean Reciprocal Rank Fusion (`0.80` Dense + `0.20` stop-word-filtered `BM25Okapi`, $k = 60$), achieving `96.0%` Top-6 Recall (`48 / 50`) and `0.7663` MRR@6 at $\approx 201.22\text{ ms}$ mean retrieval latency.

### 5. Tier 5 — Stateful Multi-Agent Reasoning (LangGraph)
* 5-node `StateGraph` (`clause_agent` $\to$ `risk_agent` $\to$ `judge_agent` $\to$ `verifier_agent` $\to$ `trust_gate`) with a conversational bypass (`is_deep_dive=True`) for direct follow-up instructions.
* Enforces a 14-field Pydantic `JudgeDecision` schema and a 2-pass reflection cap (`verification_attempts >= 2`), followed by `trust_gate` confidence calibration (`confidence_score = 50`, `"ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE"`) if critique remains unresolved.

### 6. Tier 6 — Enterprise LLM Gateway
* Provider-agnostic inference layer routing across Groq, Google Gemini, OpenRouter, and Cloudflare Workers AI with automatic rate-limit cooldown tracking, failover, and Pydantic structured output validation.

### 7. Tier 7 — Cloud Persistence (Supabase)
* **Supabase PostgreSQL:** Stores relational document records, ingestion jobs, conversation threads, query audits, and `document_chunks` (`pgvector`) in a single managed database (verified `25 / 25` concurrent pool stress success).
* **Supabase Private Storage:** Stores raw uploaded document binaries and streams them inline through authenticated backend endpoints.
* **Dual-Tier Persistent Memory:** Combines recent thread history (last 6 messages) with persistent cross-turn memory in PostgreSQL.