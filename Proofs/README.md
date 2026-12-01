<div align="center">

# AMALDA — Technical Proofs, Architectural Specifications & Empirical Verification

## Adaptive Multi-Agent Legal Document Analysis Using RAG & Explainable AI (XAI)

### Research Dossier | Architectural Specifications | Source Analyses | Empirical Verification

[![Production Backend](https://img.shields.io/badge/Backend-FastAPI%200.141.1-46E3B7?style=for-the-badge&logo=fastapi&logoColor=white)](https://amalda-backend.onrender.com)
[![Frontend](https://img.shields.io/badge/Frontend-Next.js%2016%20%7C%20React%2019-000000?style=for-the-badge&logo=next.js&logoColor=white)](#)
[![Database](https://img.shields.io/badge/Database-Supabase%20%7C%20PostgreSQL%20%7C%20pgvector-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com)
[![Retrieval](https://img.shields.io/badge/Retrieval-Weighted%20Clean%20RRF%20(80%2F20)-0D9488?style=for-the-badge)](./architecture/rag-architecture.md)
[![Multi-Agent](https://img.shields.io/badge/Orchestration-LangGraph%20%7C%205--Node%20%7C%20Max%202%20Passes-8B5CF6?style=for-the-badge)](./architecture/agent-architecture.md)
[![Benchmark](https://img.shields.io/badge/Evaluation-CUAD%20v1%20%7C%20N%3D50-2563EB?style=for-the-badge)](./evaluation/empirical-results.md)

**Department of Computer Science & Engineering — Artificial Intelligence & Machine Learning**

</div>

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
   - [1.1 Core Technical Stack](#11-core-technical-stack)
   - [1.2 Production Retrieval & Agent Parameters](#12-production-retrieval--agent-parameters)
2. [Verified Empirical Evaluation](#2-verified-empirical-evaluation)
   - [2.1 Evaluation Corpus and Composition](#21-evaluation-corpus-and-composition)
   - [2.2 Retrieval Ablation Study (Weighted Clean RRF)](#22-retrieval-ablation-study-weighted-clean-rrf)
   - [2.3 Multi-Agent Reasoning and Verification Ablation (Max 2 Passes)](#23-multi-agent-reasoning-and-verification-ablation-max-2-passes)
   - [2.4 Supporting Infrastructure and Security Verification](#24-supporting-infrastructure-and-security-verification)
3. [Updated `Proofs/` Directory and File Structure](#3-updated-proofs-directory-and-file-structure)
4. [Seven-Tier Stateless Three-Cloud Architecture](#4-seven-tier-stateless-three-cloud-architecture)
5. [Consolidated Research Figures (6 Core SVGs + 3 Scopus PNGs)](#5-consolidated-research-figures-6-core-svgs--3-scopus-pngs)
6. [Security, Multi-Tenancy, and Data Governance](#6-security-multi-tenancy-and-data-governance)
7. [Academic Integrity, Negative Results, and Reproducibility](#7-academic-integrity-negative-results-and-reproducibility)
8. [Production Deployment and Technology Stack](#8-production-deployment-and-technology-stack)
9. [Research Limitations and Trade-Offs](#9-research-limitations-and-trade-offs)
10. [Complete Documentation & Source Analysis Index](#10-complete-documentation--source-analysis-index)

---

## 1. Executive Summary

**AMALDA (Adaptive Multi-Agent Legal Document Analysis)** is a multi-tenant, stateless, three-cloud legal document analysis platform engineered to improve clause retrieval precision, contractual risk identification, evidence groundedness, and explainable remediation in commercial contract review.

Unlike single-prompt Large Language Model (LLM) wrappers that conflate document retrieval, legal extraction, risk quantification, and self-verification into a single unverified generation pass, AMALDA decouples specialized analytical responsibilities across a stateful **5-node LangGraph `StateGraph`** with bounded adversarial verification and deterministic confidence calibration:

1. **Clause Agent (`clause_agent`):** Extracts operative clauses, contractual obligations, survival terms, and defined entities from retrieved evidence chunks. Resets `verification_attempts = 0` on fresh queries and is bypassed on conversational follow-up turns (`is_deep_dive = True`) to accelerate iterative legal questioning.
2. **Risk Agent (`risk_agent`):** Evaluates liability caps, uncapped financial exposure, indemnification asymmetry, and breach triggers by cross-referencing extracted clauses against retrieved evidence and sliding short-term thread memory (`history[-6:]`).
3. **Judge Agent (`judge_agent`):** Synthesizes specialized clause and risk findings into a strict **14-field `JudgeDecision`** Pydantic v2 schema—comprising `final_verdict`, `risk_level`, `risk_percentage`, `confidence_score` (`0`–`100`), `exposure_type`, `impact`, `likelihood`, `metadata_parties`, `metadata_jurisdiction`, `metadata_governing_law`, verbatim `original_text`, `xai_analysis`, `safe_alternative`, and `strategic_action_plan`—while dynamically injecting Verifier audit critiques on retry passes (`verification_attempts += 1`).
4. **Verifier Agent (`verifier_agent`):** Executes an isolated Natural Language Inference (NLI) entailment audit of `final_verdict` against truncated source evidence (`context[:3000]`), emitting a structured `VerificationReport` (`is_faithful: bool`, `critique: str`) and routing through the conditional edge `should_rejudge` for up to **2 total Judge passes** (`verification_attempts < 2`).
5. **Trust Gate (`trust_gate_node`):** Applies a deterministic post-verification confidence calibration rule before sealing the Server-Sent Events (SSE) payload: retains the Judge's `confidence_score` ($S_{\text{judge}}$) on verified passes (`98.0%` of $N = 50$ CUAD v1 contracts), or calibrates `confidence_score = 50` and attaches the audit warning tag `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE` when assertions remain unresolved after 2 passes (`2.0%`).

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                       AMALDA 5-NODE LANGGRAPH STATEGRAPH PIPELINE                      │
├────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│  [Top-6 Weighted Clean RRF Evidence] + [Sliding Thread Memory history[-6:]]            │
│                 │                                                                      │
│                 ├──(is_deep_dive = False)──> [1. clause_agent]                         │
│                 │                                  │                                   │
│                 └──(is_deep_dive = True)───> [2. risk_agent]                           │
│                                                    │                                   │
│                                                    v                                   │
│                 ┌──────────────────────────> [3. judge_agent] (14-Field JudgeDecision) │
│                 │                                  │                                   │
│        (critique != "" AND                         v                                   │
│         attempts < 2)                        [4. verifier_agent] (NLI vs context[:3k]) │
│                 │                                  │                                   │
│                 └────────────────────── [should_rejudge Edge]                          │
│                                                    │                                   │
│                                    (critique == "" OR attempts >= 2)                   │
│                                                    │                                   │
│                                                    v                                   │
│                                              [5. trust_gate_node] ──> [SSE Complete]   │
│                                                                                        │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

### 1.1 Core Technical Stack

| Component | Production Technology | Architectural Role |
| :--- | :--- | :--- |
| **Frontend & Edge Hosting** | Next.js 16 (App Router), React 19, TailwindCSS v4, Cloudflare Pages | Workspace UI, `3.5 s` TanStack Query polling, `react-pdf` viewer, and server-side BFF proxy |
| **Backend Compute** | FastAPI `0.141.1`, Uvicorn ASGI, Python 3.12+ on Stateless Render Docker | REST APIs, unbuffered SSE streaming, dual-track ingestion, and 5-node LangGraph execution |
| **Relational & Vector DB** | Supabase PostgreSQL + `pgvector` (`extensions.vector(768)`) | Multi-tenant tables (`user_id` indexed), dual-tier memory, audit logs, and cosine (`<=>`) search |
| **Private Object Storage** | Supabase Private Object Storage (`httpx`) | Encrypted raw contract binaries across 9 formats with synchronized cascade deletion |
| **Embedding Model** | Google `gemini-embedding-001` (HTTP API, 768-dim, batch size `50`) | Cloud dense vector generation with zero local ONNX compute footprint |
| **Lexical Retrieval** | `BM25Okapi` with stop-word-filtered tokenization (`_tokenize_clean()`) | Lexical ranking over legal terms and exact clause/statutory markers |
| **Hybrid Fusion** | Weighted Clean RRF (`0.80` Dense + `0.20` Clean BM25, $k = 60$, Top-20 $\to$ Top-6) | High-recall evidence selection (`96.0%` Hit@6, `0.7663` MRR@6 on $N = 50$ CUAD v1) |
| **Multi-Provider Gateway** | `EnterpriseLLMGateway` (Groq, Google Gemini, OpenRouter, Cloudflare Workers AI) | Automated failover, HTTP `429` cooldowns, `3600 s` auth circuit breaker, and Pydantic v2 validation |
| **Document & OCR Engine** | PyMuPDF (`fitz`) + Tesseract OCR (`5.3.x` / `pytesseract`, $< 50$ chars/page @ 300 DPI) | Two-phase MIME/ZIP validation and dual-track text recovery across 9 formats |

### 1.2 Production Retrieval & Agent Parameters

| Parameter | Production Setting | Notes |
| :--- | ---: | :--- |
| **Dense retrieval weight ($\alpha_{\text{dense}}$)** | `0.80` | Supabase `pgvector` cosine similarity ($1 - d_{\cos}$, operator `<=>`) over Top-20 pool |
| **Lexical retrieval weight ($\alpha_{\text{bm25}}$)** | `0.20` | Stop-word & legal-boilerplate filtered `BM25Okapi` ($\approx 4.56\text{ ms}$ rerank overhead) |
| **RRF smoothing constant ($k$)** | `60` | $\text{RRF}_{\text{clean}}(c_i) = \frac{0.80}{60 + r_{\text{dense}}(c_i)} + \frac{0.20}{60 + r_{\text{bm25}}(c_i)}$ |
| **Candidate pool / Final Top-$K$** | `20` / `6` | `WHERE user_id = %s` tenant filter enforced prior to ranking |
| **Embedding dimensionality** | `768` | `gemini-embedding-001` batched in groups of `50` chunks |
| **Sliding chunk window / overlap** | $\approx 1,000$ / $\approx 200$ chars | Empirical mean chunk length: $940 \pm 85$ characters |
| **Max verification passes** | `2` (`attempts < 2`) | Bounded reflection loop; unresolved 2-pass outputs calibrate `confidence_score = 50` |
| **Structured output schema** | `14` fields | `JudgeDecision` (Pydantic v2) persisted to `chat_messages` and `query_audits` |

---

## 2. Verified Empirical Evaluation

### 2.1 Evaluation Corpus and Composition

All retrieval and multi-agent benchmark experiments are executed on **50 distinct commercial contracts** sampled from the official **CUAD v1 (`CUAD_v1.json`)** dataset (Hendrycks et al., NeurIPS 2021), spanning 14 high-risk legal clause categories and indexed into Supabase `pgvector` under the isolated benchmark tenant `user_id = "scopus_eval_cuad50"`.

| Legal Clause Category | Contracts | Share of Corpus |
| :--- | ---: | ---: |
| Governing Law | 8 | 16.0% |
| Termination for Convenience | 4 | 8.0% |
| Non-Compete | 4 | 8.0% |
| Anti-Assignment | 4 | 8.0% |
| Exclusivity | 4 | 8.0% |
| Change of Control | 4 | 8.0% |
| IP Ownership Assignment | 4 | 8.0% |
| Warranty Duration | 3 | 6.0% |
| Post-Termination Services | 3 | 6.0% |
| Cap on Liability | 3 | 6.0% |
| Audit Rights | 3 | 6.0% |
| Insurance | 3 | 6.0% |
| Uncapped Liability | 2 | 4.0% |
| Liquidated Damages | 1 | 2.0% |
| **Total** | **50** | **100.0%** |

---

### 2.2 Retrieval Ablation Study (Weighted Clean RRF)

Four retrieval configurations were benchmarked over the exact same tenant-scoped `pgvector` Top-20 candidate pool ($K = 6$, $k = 60$, $N = 50$):

| Retrieval Configuration | Hit@1 | Hit@3 | Hit@6 | MRR@6 | Mean Latency |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Dense-Only (`pgvector` Cosine `<=>`) | **72.0%** | **90.0%** | **96.0%** | **0.8187** | 196.66 ms |
| Naive Hybrid RRF (`50/50`, raw `.split()`) | 44.0% | 82.0% | 96.0% | 0.6280 | 206.36 ms |
| Weighted Clean RRF (`75/25` + Stop-Word Filter) | 62.0% | 88.0% | 96.0% | 0.7647 | $\approx 201.22\text{ ms}$ |
| **Weighted Clean RRF (`80/20` + Stop-Word Filter — Production)** | **62.0%** | **90.0%** | **96.0%** | **0.7663** | **$\approx 201.22\text{ ms}$** |

Key empirical findings from the retrieval ablation (`run_phase2b2_weighted_rrf.py`):

- **Top-6 Evidence Coverage:** Production `80/20` Weighted Clean RRF achieves **96.0% Hit@6 (`48 / 50` contracts)**, matching dense-only retrieval at both `Hit@3` (`90.0%`) and `Hit@6` (`96.0%`).
- **Gain Over Naive Hybrid RRF:** Improves `Hit@1` by **+18.0 percentage points** (`44.0%` $\to$ `62.0%`), `Hit@3` by **+8.0 percentage points** (`82.0%` $\to$ `90.0%`), and `MRR@6` by **+0.1383** (`0.6280` $\to$ `0.7663`) by stripping English stop-words and legal-prompt boilerplate (`"analyze"`, `"clause"`, `"contract"`, `"agreement"`, `"quote"`, `"legal"`, `"risk"`) and weighting dense semantic similarity at `0.80`.
- **Rank-1 Precision Trade-Off:** Dense-only retrieval achieved higher `Hit@1` (`72.0%` vs. `62.0%`) and `MRR@6` (`0.8187` vs. `0.7663`) on this corpus, while `80/20` Clean RRF preserves exact lexical and statutory term matching at a negligible $\approx 4.56\text{ ms}$ reranking overhead ($\approx 201.22\text{ ms}$ total mean retrieval latency).

---

### 2.3 Multi-Agent Reasoning and Verification Ablation (Max 2 Passes)

Three pipeline configurations were evaluated across the same $N = 50$ CUAD v1 contracts using the Top-6 retrieved evidence chunks (`run_phase3_ablation.py`):

| Evaluation Metric | Mode 1: Single-LLM RAG | Mode 2: AMALDA (No Verifier) | Mode 3: AMALDA Full (+ Verifier & Gate) |
| :--- | ---: | ---: | ---: |
| **Verbatim Quote Groundedness** | **96.0%** | 94.0% | 94.0% |
| **CUAD Ground-Truth Recall** | 84.0% | **88.0%** | 82.0% |
| **Mean Confidence Score** | 90.32 | 90.64 | 90.00 |
| **Verifier Self-Correction Rate** | — | — | **28.0% (`14 / 50`, mean `1.28` passes)** |
| **Trust Gate Warning Flag Rate** | — | — | **2.0% (`1 / 50`, Contract #25)** |
| **Gateway Completion Rate** | 100.0% | 100.0% | **100.0% (`50 / 50`, 0 crashes)** |
| **Median Turn Latency** | **3.60 s** | 17.30 s | 24.91 s |
| **Mean Turn Latency (incl. Failover)** | 7.04 s | 34.38 s | 40.56 s |

Key empirical findings from the multi-agent ablation:

- **Multi-Agent Recall Gain:** Separating specialized clause extraction and risk evaluation (Mode 2) improves CUAD ground-truth recall by **+4.0 percentage points** (`84.0%` $\to$ `88.0%`) over Single-LLM RAG.
- **Bounded 2-Pass Self-Correction & Trust Gate:** The Verifier triggered Judge rewrites on **28.0% (`14 / 50`)** of contracts (mean `1.28` verification passes per contract). On **Contract #25** (*Uncapped Liability*), verification remained unresolved after 2 passes, prompting `trust_gate_node` to calibrate `confidence_score = 50` and attach `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE` (**2.0%** flag rate; **98.0%** certified pass rate).
- **Conservative Paraphrasing Trade-Off:** Full AMALDA (Mode 3) recorded `82.0%` strict CUAD substring recall (vs. `88.0%` in Mode 2) across **Contracts #18, #48, and #50**, where verification-driven rewrites paraphrased clause text for strict NLI entailment rather than preserving literal substring spans.
- **Right-Skewed Failover Latency:** Upstream provider rate-limit cooldowns (e.g., Contract #22) skew mean latency (`40.56 s`) above median latency (`24.91 s`), while live Server-Sent Events (SSE) stream incremental node progress to the workspace UI.

---

### 2.4 Supporting Infrastructure and Security Verification

| Verification Dimension | Evaluated Metric | Measured Result | Evidence Artifact | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Multi-Format Ingestion** | 9-Format Parser Matrix | **100.0% (`9 / 9` formats)** | `research_evidence/ingestion/format_compatibility_matrix.csv` | VERIFIED |
| **OCR Fallback Fidelity** | $< 50$ chars/page @ 300 DPI | **100.0% (`4 / 4` exact matches)** | `research_evidence/ocr/ocr_accuracy_benchmarks.json` | VERIFIED |
| **DB Pool Concurrency** | 25 Simultaneous Threads | **100.0% (`25 / 25` completed)** | `research_evidence/database/db_stress_and_pooling.json` | VERIFIED |
| **DB Pool Latency** | Min / Mean / Max | **538.16 ms / 7,034.64 ms / 9,535.37 ms** | `research_evidence/database/db_stress_and_pooling.json` | VERIFIED |
| **API Authentication** | `X-API-Key` Header Matrix | **100.0% (`4 / 4` scenarios)** | `research_evidence/api/api_verification_matrix.json` | VERIFIED |
| **Security Vector Audit** | Path Traversal, SQLi, MIME Spoof | **2 / 3 vectors mitigated (66.7%)** + `user_id` scope | `research_evidence/security/security_audit_report.json` | VERIFIED |

---

## 3. Updated `Proofs/` Directory and File Structure

To eliminate visual and structural redundancy across the documentation suite, `Proofs/figures/` has been streamlined to **6 consolidated core SVGs** (plus the **3 Scopus-ready PNGs**), and all specification tables, source analyses, and UI docs have been updated to reflect the stateless **Cloudflare Pages + Render + Supabase (`pgvector` + Private Storage)** architecture:

```text
Proofs/
│
├── README.md
│   └── Master technical proofs, architecture, and empirical verification dossier
│
├── tables/
│   ├── Table-1.1-Functional-Requirements.md          # FR-01 to FR-12 (14-field JudgeDecision, Max 2 passes, Supabase/pgvector)
│   ├── Table-1.2-Non-Functional-Requirements.md      # NFR-SEC, NFR-PERF, NFR-REL, NFR-SCA, NFR-USA, NFR-XAI
│   ├── Table-1.3-Hardware-Software-Requirements.md   # Stateless Render, Cloudflare Pages, Supabase Cloud & Python/JS stack
│   └── Table-1.4-Performance-Scalability-Parameters.md # Configured limits vs. N=50 CUAD v1 & stress metrics
│
├── equations/
│   └── Equation-1.1-Mathematical-Formulation.md      # Weighted Clean RRF (80/20, k=60), NLI entailment & Trust Gate math
│
├── algorithms/
│   ├── Algorithm-1.1-Adaptive-Multi-Agent-Analysis.md
│   └── Algorithm-1.2-Document-Indexing-Retrieval-Generation.md
│
├── architecture/
│   ├── system-architecture-overview.md
│   ├── api-architecture.md
│   ├── agent-architecture.md
│   ├── rag-architecture.md
│   ├── database-architecture.md
│   ├── deployment-architecture.md
│   └── frontend-architecture.md
│
├── database/
│   └── schema-documentation.md
│
├── evaluation/
│   ├── evaluation-methodology.md
│   └── empirical-results.md
│
├── api/
│   └── api-documentation.md
│
├── ui/
│   └── ui-screens-documentation.md                   # 5 workspace screens, 3.5s polling, SSE stepper, react-pdf viewer
│
├── source-analysis/
│   ├── agent-analysis.md                             # graph.py, api_models.py, llm_gateway.py (5-node, Max 2 passes)
│   ├── architecture-analysis.md                      # main.py, render.yaml, Dockerfile, layout.tsx, proxy.ts (3-cloud)
│   ├── backend-analysis.md                           # api_router.py, documents.py, analysis.py, security.py, llm_gateway.py
│   ├── database-analysis.md                          # models.py, session.py, vector_store.py, db_queue.py, memory_service.py
│   ├── deployment-analysis.md                        # Stateless Render, Cloudflare Pages, Supabase Private Storage
│   ├── frontend-analysis.md                          # Next.js 16 BFF, Supabase Auth JWT, SSE stream, CustomDocumentViewer
│   ├── integration-analysis.md                       # SSE bridge (/api/analyze/stream), 3.5s polling, cascade delete
│   └── rag-analysis.md                               # registry.py, pdf_parser.py (<50 chars/pg), vector_store.py (80/20 RRF)
│
├── diagrams/
│   ├── Figure-1.10-UML-Sequence-Diagram.puml         # Updated to Cloudflare Pages, Render, Supabase pgvector & Max 2 passes
│   └── Mermaid (.mmd) and PlantUML (.puml) sources
│
└── figures/
    ├── final-6-svgs/                                 # Consolidated 6 most essential research figures (Plus Jakarta Sans)
    │   ├── Figure-1-Overall-System-Design.svg
    │   ├── Figure-2-Weighted-Clean-RRF-Algorithm-Workflow.svg
    │   ├── Figure-3-Multi-Agent-Reasoning-Verification-Module.svg
    │   ├── Figure-4-Database-Schema-Evidence-Model.svg
    │   ├── Figure-5-Retrieval-Performance-vs-Top-K.svg
    │   └── Figure-6-Quality-Latency-Trade-Off-Ablation.svg
    ├── chapter-1/                                    # Legacy chapter-1 rendered SVGs (prune redundant ones per audit)
    ├── chapter-2/                                    # Legacy chapter-2 rendered SVGs (prune redundant ones per audit)
    └── scopus/
        └── rendered/
            ├── fig_scopus_1_retrieval_ablation.png
            ├── fig_scopus_2_agent_ablation.png
            └── fig_scopus_3_latency_profile.png
```

---

## 4. Seven-Tier Stateless Three-Cloud Architecture

AMALDA separates frontend edge presentation, stateless compute, hybrid retrieval, stateful multi-agent reasoning, multi-provider LLM inference, and cloud persistence across **Cloudflare Pages**, **Render Docker**, and **Supabase Cloud**:

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                       AMALDA THREE-CLOUD STATELESS TOPOLOGY                            │
├────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│  [CLOUD 1: CLOUDFLARE PAGES EDGE]                                                      │
│   └── Tier 1: Next.js 16 (App Router) + React 19 + TanStack Query (3.5 s Polling)      │
│               + CustomDocumentViewer (react-pdf) + BFF Proxy (Supabase Auth JWT)       │
│                     │  HTTPS REST & Unbuffered SSE (X-API-Key + Tenant user_id)        │
│                     v                                                                  │
│  [CLOUD 2: STATELESS RENDER DOCKER (python:3.12-slim — ZERO LOCAL DISK STATE)]         │
│   ├── Tier 2: FastAPI 0.141.1 + Uvicorn ASGI + Constant-Time Auth + SlowAPI (10/min)   │
│   ├── Tier 3: Dual-Track Ingestion (9 Formats, Magic-Byte MIME, <50 chars/pg OCR)      │
│   ├── Tier 4: Weighted Clean RRF (80/20, k=60) Reranker (Top-20 Pool -> Top-6 Chunks)    │
│   ├── Tier 5: 5-Node LangGraph StateGraph (Clause -> Risk -> Judge -> Verifier -> Gate)│
│   └── Tier 6: EnterpriseLLMGateway (Groq -> Gemini -> OpenRouter -> Cloudflare AI)     │
│                     │  Pooled PostgreSQL + pgvector (<=>) + Authenticated httpx        │
│                     v                                                                  │
│  [CLOUD 3: SUPABASE CLOUD PERSISTENCE & AUTH]                                          │
│   └── Tier 7: PostgreSQL (Multi-Tenant Tables) + pgvector (vector(768))                │
│               + Supabase Private Object Storage + Supabase Auth JWT                    │
│                                                                                        │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

### Detailed Tier Decomposition

- **Tier 1 — Presentation & Edge Workspace (Cloudflare Pages):** Next.js 16 (App Router) + React 19 + TailwindCSS v4 + TanStack Query (`3.5 s` status polling) + `react-pdf` (`CustomDocumentViewer.tsx`) + server-side BFF proxy routes injecting `X-API-Key` and verifying Supabase Auth JWTs via `proxy.ts`.
- **Tier 2 — Stateless API Gateway & Orchestration (Render Docker — Python 3.12):** FastAPI `0.141.1` + Uvicorn ASGI with **zero persistent local disk state**, constant-time `X-API-Key` authentication (`secrets.compare_digest`), multi-tenant `user_id` isolation, and `SlowAPI` rate limiting (`10 req/min` on uploads).
- **Tier 3 — Dual-Track Document Processing:** `ExtractorRegistry` (`python-magic` + ZIP/XML validation across 9 formats), `pdf_parser.py` (`PyMuPDF` + $< 50$ chars/page 300 DPI `pytesseract` OCR fallback), sliding-window chunking ($\approx 1,000$ chars, $\approx 200$-char overlap; mean $940 \pm 85$ chars), and background `db_queue.py` worker polling `ingestion_jobs`.
- **Tier 4 — Cloud Vector & Weighted Clean Hybrid Retrieval:** `gemini-embedding-001` (768-dim, batch size `50`), Supabase `pgvector` (`document_chunks`, `extensions.vector(768)`, `<=>` cosine search filtered by `WHERE user_id = %s`, Top-20 pool), and `80/20` Weighted Clean RRF (`0.80` dense + `0.20` stop-word-filtered `BM25Okapi`, $k = 60$) returning Top-6 chunks.
- **Tier 5 — Stateful Multi-Agent Reasoning (LangGraph):** 5-node `StateGraph` (`clause_agent` $\to$ `risk_agent` $\to$ `judge_agent` $\to$ `verifier_agent` $\to$ `trust_gate_node`) with `AgentState`, `history[-6:]` thread memory, `is_deep_dive` bypass, bounded 2-pass critique reflection (`verification_attempts < 2`), and deterministic `confidence_score = 50` calibration (`ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE`).
- **Tier 6 — Enterprise LLM Gateway:** Multi-provider failover and cooldown routing across **Groq**, **Google Gemini**, **OpenRouter**, and **Cloudflare Workers AI** with Pydantic v2 schema enforcement (14-field `JudgeDecision` and `VerificationReport`).
- **Tier 7 — Supabase Cloud Persistence:** Managed PostgreSQL (`document_records`, `conversation_threads`, `chat_messages`, `query_audits`, `analysis_jobs`, `work_units`, `ingestion_jobs`), `pgvector` `document_chunks`, Supabase Private Object Storage (encrypted binaries via `httpx` with synchronized cascade deletion), and dual-tier conversational memory.

---

## 5. Consolidated Research Figures (6 Core SVGs + 3 Scopus PNGs)

For thesis and Scopus manuscript clarity, redundant diagrams from earlier `chapter-1/` and `chapter-2/` drafts were pruned down to **6 essential, XML-validated SVGs** paired with the **3 high-resolution Scopus PNGs**:

| Figure ID | Asset File | Research & Evaluation Contribution |
| :--- | :--- | :--- |
| **Figure 1** | `figures/final-6-svgs/Figure-1-Overall-System-Design.svg` | Full stateless three-cloud architecture, 5-node LangGraph graph, and 4-provider LLM gateway |
| **Figure 2** | `figures/final-6-svgs/Figure-2-Weighted-Clean-RRF-Algorithm-Workflow.svg` | `80/20` Weighted Clean RRF formula ($k = 60$), `pgvector` Top-20 pool, and stop-word-filtered `BM25Okapi` |
| **Figure 3** | `figures/final-6-svgs/Figure-3-Multi-Agent-Reasoning-Verification-Module.svg` | `AgentState`, 14-field `JudgeDecision`, `VerificationReport`, bounded 2-pass loop, and Trust Gate |
| **Figure 4** | `figures/final-6-svgs/Figure-4-Database-Schema-Evidence-Model.svg` | Multi-tenant Supabase PostgreSQL tables, `document_chunks` (`vector(768)`), and Private Storage |
| **Figure 5** | `figures/final-6-svgs/Figure-5-Retrieval-Performance-vs-Top-K.svg` | $N = 50$ CUAD v1 recall curves (`Hit@1`, `Hit@3`, `Hit@6`) across Dense, Naive `50/50`, and `80/20` Clean RRF |
| **Figure 6** | `figures/final-6-svgs/Figure-6-Quality-Latency-Trade-Off-Ablation.svg` | Phase 3 multi-agent ablation plotting recall and groundedness vs. median latency (`3.60 s`, `17.30 s`, `24.91 s`) |
| **Scopus Fig. 1** | `figures/scopus/rendered/fig_scopus_1_retrieval_ablation.png` | 300 DPI grouped bar chart across `Hit@1`, `Hit@3`, `Hit@6`, and `MRR@6` ($N = 50$ CUAD v1) |
| **Scopus Fig. 2** | `figures/scopus/rendered/fig_scopus_2_agent_ablation.png` | 300 DPI multi-agent ablation chart with `28%` self-correction (`14/50`) and `2%` Trust Gate (`1/50`) callout |
| **Scopus Fig. 3** | `figures/scopus/rendered/fig_scopus_3_latency_profile.png` | 300 DPI median vs. mean (including failover) turn latency across Modes 1–3 ($N = 50$ CUAD v1) |

---

## 6. Security, Multi-Tenancy, and Data Governance

AMALDA enforces defense-in-depth across the edge proxy, stateless API tier, and cloud persistence layer:

- **Per-Tenant `user_id` Isolation:** Every document record, conversation thread, `pgvector` chunk search (`WHERE user_id = %s`), binary stream, and cascade delete enforces strict tenant isolation derived from verified Supabase Auth JWT sessions in `proxy.ts`.
- **Server-Side Credential Shield:** Next.js 16 BFF route handlers and Server Actions (`engine-actions.ts`) execute strictly server-side, injecting `X-API-Key` (`BACKEND_API_KEY`) and keeping `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, Cloudflare credentials, and Supabase database secrets completely out of browser bundles.
- **Constant-Time Auth & Rate Limiting:** `get_api_key()` in `backend/app/core/security.py` uses `secrets.compare_digest()` to prevent timing side-channel attacks (`100.0%` pass rate across `4 / 4` auth matrix scenarios), paired with `SlowAPI` (`10 req/min` upload rate limit) and two-phase `python-magic` + ZIP/XML validation across 9 formats.
- **External Cloud Processing & Private Storage:** Raw contract binaries reside in Supabase Private Object Storage (accessed via authenticated `httpx` streams and in-memory Blob URLs in `CustomDocumentViewer.tsx`). Chunk text and prompts are transmitted over HTTPS to Google's `gemini-embedding-001` API and configured `EnterpriseLLMGateway` providers—an explicit data-governance consideration for enterprise legal deployments.

| Security Layer | Control Mechanism | Verification Evidence |
| :--- | :--- | :--- |
| **Edge Session Guard** | Supabase Auth JWT validation in `proxy.ts` extracting tenant `user_id` | Protected `(workspace)` route enforcement |
| **Service-to-Service Auth** | Constant-time `secrets.compare_digest()` on `X-API-Key` (`security.py`) | `4 / 4` auth matrix scenarios (`100.0%`) |
| **Abuse & Quota Protection** | `SlowAPI` token-bucket rate limiter (`10 req/min` upload throttling) | HTTP `429` enforcement in `main.py` |
| **Ingestion Hardening** | `python-magic` MIME sniffing + Office Open XML archive validation | `9 / 9` formats validated (`100.0%`) |
| **Data & Vector Isolation** | Parameterized SQL + mandatory `WHERE user_id = %s` scoping + cascade delete | `2 / 3` security audit vectors (`66.7%`) + DB isolation |

---

## 7. Academic Integrity, Negative Results, and Reproducibility

To preserve scientific rigor and transparency, all unfavorable findings and trade-offs from the $N = 50$ CUAD v1 and infrastructure suites are explicitly reported alongside headline improvements:

- **Retrieval Misses (`4.0%` at $K = 6$):** Two of 50 CUAD v1 contracts did not surface the lawyer-annotated ground-truth clause within the Top-6 window (`96.0% Hit@6`, `48 / 50`).
- **Rank-1 Precision Trade-Off:** Dense-only `pgvector` retrieval achieved `72.0% Hit@1` (`0.8187 MRR@6`) vs. `62.0% Hit@1` (`0.7663 MRR@6`) for `80/20` Weighted Clean RRF, though `80/20` Clean RRF recovered `+18.0% Hit@1` and `+0.1383 MRR@6` over naive `50/50` RRF while preserving exact lexical matching.
- **Strict Substring Recall Trade-Off:** Full AMALDA (Mode 3) achieved `82.0%` CUAD ground-truth substring recall vs. `88.0%` for AMALDA without Verifier (Mode 2) across **Contracts #18, #48, and #50** due to conservative paraphrasing during verification rewrites.
- **Failover Latency Skew:** Upstream provider cooldowns inflate mean latency (`40.56 s` in Mode 3) above median latency (`24.91 s`), mitigated in the UI by real-time SSE node streaming.

### Reproducibility & Benchmark Artifacts

All raw benchmark outputs, per-contract evaluation logs, and infrastructure verification reports are preserved in the repository for independent inspection:

- **Retrieval & Multi-Agent Benchmark Outputs (`../benchmarks/results/`):**
  - `phase2b2_weighted_rrf_summary.json` & `phase2b2_weighted_rrf_results.csv`
  - `phase3_ablation_summary.json`, `phase3_ablation_results.csv`, & `phase3_checkpoint.jsonl`
- **Infrastructure & Security Verification Reports (`../research_evidence/`):**
  - `ingestion/format_compatibility_matrix.csv` & `ocr/ocr_accuracy_benchmarks.json`
  - `database/db_stress_and_pooling.json`
  - `api/api_verification_matrix.json`
  - `security/security_audit_report.json` & `security/bandit_scan_results.txt`
  - `visual_proofs/fig1_format_compatibility.png` & `visual_proofs/fig2_db_stress_latency.png`

---

## 8. Production Deployment and Technology Stack

| Layer | Platform / Technology | Role |
| :--- | :--- | :--- |
| **Frontend Hosting** | Cloudflare Pages | Edge delivery of Next.js 16 App Router UI and BFF proxy routes |
| **Frontend Framework** | Next.js `16.0.x` + React `19.0.x` + TypeScript `5.x` + TailwindCSS `v4.x` | Workspace UI, `3.5 s` TanStack Query polling, `react-pdf` viewer, Supabase Auth |
| **Backend Hosting** | Stateless Render Docker (`python:3.12-slim`) | FastAPI `0.141.1` + Uvicorn `0.34.0` ASGI with zero local disk state |
| **Ingestion & OCR** | PyMuPDF (`fitz 1.25.3`), Tesseract OCR (`5.3.x`), `python-magic`, `db_queue.py` | 9-format extraction, $< 50$ chars/page @ 300 DPI OCR, background queue |
| **Database & Vector Store** | Supabase PostgreSQL + `pgvector` (`vector(768)`) + Private Storage | Relational tables, dual-tier memory, audit logs, cosine search, private PDFs |
| **Embeddings & LLMs** | `gemini-embedding-001` + `EnterpriseLLMGateway` (Groq, Gemini, OpenRouter, CF) | 768-d embeddings, multi-provider failover, cooldown routing, Pydantic v2 validation |

- **Production Backend Endpoint:** [https://amalda-backend.onrender.com](https://amalda-backend.onrender.com)
- **Cloud Persistence & Auth Platform:** [https://supabase.com](https://supabase.com)
- **Frontend Edge Platform:** Cloudflare Pages

---

## 9. Research Limitations and Trade-Offs

| Dimension | Observed Limitation or Trade-Off |
| :--- | :--- |
| **Corpus Scope** | Evaluated on $N = 50$ CUAD v1 commercial contracts across 14 categories; broader jurisdictions and contract types warrant further study. |
| **Rank-1 Retrieval** | Dense-only retrieval (`72.0% Hit@1`) outperformed `80/20` Clean RRF (`62.0% Hit@1`) at Rank 1 while tying at `Hit@3` (`90.0%`) and `Hit@6` (`96.0%`). |
| **Retrieval Misses** | `2 / 50` contracts (`4.0%`) fell outside Top-6 retrieval in both dense-only and `80/20` Clean RRF runs. |
| **Multi-Agent Latency** | Full 5-node pipeline (`24.91 s` median, `40.56 s` mean) is slower than Single-LLM RAG (`3.60 s` median, `7.04 s` mean), mitigated by SSE streaming. |
| **Verifier Paraphrasing** | Full verification (`82.0%` recall) traded literal CUAD substring recall (`88.0%` without Verifier) for NLI entailment conservatism on 3 contracts (`#18`, `#48`, `#50`). |
| **Upstream Dependencies** | Cloud LLM and embedding APIs remain subject to rate limits, network jitter, and external data-governance policies. |
| **DB Burst Distribution** | 25-thread pool stress completed `25 / 25` requests with latency ranging from `538.16 ms` to `9,535.37 ms` (mean `7,034.64 ms`). |

---

## 10. Complete Documentation & Source Analysis Index

| Category | File | Summary |
| :--- | :--- | :--- |
| **Tables** | `Table-1.1-Functional-Requirements.md` | Functional requirements `FR-01` to `FR-12` mapped to code and verification status |
| **Tables** | `Table-1.2-Non-Functional-Requirements.md` | Security, performance, reliability, scalability, usability, and XAI requirements |
| **Tables** | `Table-1.3-Hardware-Software-Requirements.md` | Stateless Render, Cloudflare Pages, and Supabase infrastructure & package matrix |
| **Tables** | `Table-1.4-Performance-Scalability-Parameters.md` | Configured limits vs. empirical $N = 50$ CUAD v1 and stress-test measurements |
| **Math & Algorithms** | `Equation-1.1-Mathematical-Formulation.md` | Formal mathematical specification of Weighted Clean RRF, NLI audit, and Trust Gate |
| **Math & Algorithms** | `Algorithm-1.1-Adaptive-Multi-Agent-Analysis.md` | 5-node LangGraph execution, bounded 2-pass loop, and confidence calibration |
| **Math & Algorithms** | `Algorithm-1.2-Document-Indexing-Retrieval-Generation.md` | Ingestion, OCR, 768-d embedding, `80/20` Clean RRF, and SSE generation |
| **Source Analysis** | `agent-analysis.md` | `graph.py`, `api_models.py`, and `llm_gateway.py` implementation audit |
| **Source Analysis** | `architecture-analysis.md` | Three-cloud system boundary, `main.py` lifespan, and `proxy.ts` JWT guard |
| **Source Analysis** | `backend-analysis.md` | Router security, `documents.py` & `analysis.py` endpoints, and gateway failover |
| **Source Analysis** | `database-analysis.md` | Supabase PostgreSQL, `pgvector`, Private Storage, `db_queue.py`, and `25/25` stress |
| **Source Analysis** | `deployment-analysis.md` | Stateless Render Docker, Cloudflare Pages BFF, and Supabase storage design |
| **Source Analysis** | `frontend-analysis.md` | Next.js 16 BFF, SSE stepper, `3.5 s` polling, and `CustomDocumentViewer.tsx` |
| **Source Analysis** | `integration-analysis.md` | End-to-end SSE event bridge, ingestion polling, and synchronized cascade delete |
| **Source Analysis** | `rag-analysis.md` | 9-format parser sniffing, $< 50$ chars/page OCR, 768-d `pgvector`, and `80/20` RRF |
| **UI & Diagrams** | `ui-screens-documentation.md` | Five workspace screens, side-by-side `react-pdf` viewer, and SSE adjudication flow |
| **UI & Diagrams** | `Figure-1.10-UML-Sequence-Diagram.puml` | End-to-end sequence diagram for Cloudflare Pages, Render, Supabase, and LangGraph |

---

<div align="center">

**AMALDA**  
*Adaptive Multi-Agent Legal Document Analysis Using RAG & Explainable AI*  
Technical Proofs • System Architecture • Source Code Analyses • Empirical Verification  

**Department of Computer Science & Engineering**  
Artificial Intelligence & Machine Learning  

*End of Technical Proofs and Empirical Evaluation Dossier.*

</div>