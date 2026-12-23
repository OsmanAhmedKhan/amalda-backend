<div align="center">

<img src="https://amaldalegal.pages.dev/icon.svg" alt="AMALDA Legal" width="72" height="72" />

# Legal Disclaimer & Limitation of Liability

### AMALDA Backend Engine (`amalda-backend`)
*Adaptive Multi-Agent Legal Document Analysis — Stateless FastAPI, Hybrid RRF & LangGraph Core*

<p align="center">
  <a href="https://amalda-backend.onrender.com/health"><img src="https://img.shields.io/badge/Backend_Service-amalda--backend.onrender.com-000000?style=for-the-badge&logo=fastapi&logoColor=white" alt="Backend Service" /></a>
  <a href="https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/DISCLAIMER.md"><img src="https://img.shields.io/badge/Frontend_Disclaimer-amalda--frontend-CC0000?style=for-the-badge&logo=github&logoColor=white" alt="Frontend Disclaimer" /></a>
  <a href="https://amaldalegal.pages.dev"><img src="https://img.shields.io/badge/Live_Workspace-amaldalegal.pages.dev-24292F?style=for-the-badge&logo=cloudflare&logoColor=white" alt="Live Workspace" /></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Document-DISCLAIMER.md-111111?style=flat-square" alt="Document: DISCLAIMER.md" />
  <img src="https://img.shields.io/badge/Classification-Legal_%26_Governance_Notice-CC0000?style=flat-square" alt="Legal and Governance Notice" />
  <img src="https://img.shields.io/badge/Status-Not_Legal_Advice-000000?style=flat-square" alt="Not Legal Advice" />
  <img src="https://img.shields.io/badge/Attorney--Client_Relationship-None_Established-000000?style=flat-square" alt="No Attorney-Client Relationship" />
  <img src="https://img.shields.io/badge/License-MIT_(As--Is_Basis)-333333?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="#1-not-legal-advice">Not Legal Advice</a> &nbsp;·&nbsp;
  <a href="#2-no-attorney-client-relationship--no-fiduciary-duty">No Representation</a> &nbsp;·&nbsp;
  <a href="#4-probabilistic-ai-verification-indicators--empirical-error-envelope">AI Limitations</a> &nbsp;·&nbsp;
  <a href="#6-document-authorization-confidentiality--user-responsibility">User Responsibility</a> &nbsp;·&nbsp;
  <a href="#9-complete-assumption-of-risk--zero-liability">Zero Liability</a> &nbsp;·&nbsp;
  <a href="#13-pre-reliance-verification-checklist">Counsel Checklist</a>
</p>

</div>

---

> [!CAUTION]
> **MANDATORY NOTICE — READ BEFORE DEPLOYING, INTEGRATING, QUERYING, OR RELYING UPON THIS ENGINE.**  
> **AMALDA Backend (`amalda-backend`)** is the stateless Python/FastAPI multi-agent backend for **AMALDA (Adaptive Multi-Agent Legal Document Analysis)**—an advanced technical information extraction engine designed exclusively to assist with document navigation, structural synthesis, clause redlining, and risk highlighting. **It is NOT a law firm, does NOT practice law, and does NOT generate binding legal advice.** By accessing, deploying, integrating, or using this software in any capacity, you unconditionally acknowledge the complete assumption of risk and zero-liability terms set forth in this document.

> [!NOTE]
> **Companion Frontend Workspace Disclaimer:**  
> This notice governs the **AMALDA Backend Engine** (`amalda-backend`), including its FastAPI routes, 9-format extraction & OCR pipeline, Supabase PostgreSQL/`pgvector` persistence, 80/20 Weighted Clean RRF retrieval, `EnterpriseLLMGateway`, 5-node LangGraph multi-agent adjudication, and account erasure endpoints. For the disclaimer governing the Next.js 16 web workspace, edge BFF proxies, and UI rendering layer, please refer to the **[AMALDA Frontend Legal Disclaimer](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/DISCLAIMER.md)**.

---

## Document Control & Governance Metadata

| Attribute | Specification |
| :--- | :--- |
| **Document Identifier** | `AMALDA-BE-LEGAL-DISCLAIMER` |
| **Covered System** | **AMALDA Backend Engine** (`amalda-backend`, Python 3.12+ / FastAPI / LangGraph / Supabase `pgvector`) |
| **Production Service URL** | [`https://amalda-backend.onrender.com`](https://amalda-backend.onrender.com) · Health: [`/health`](https://amalda-backend.onrender.com/health) |
| **Companion Frontend Repo** | [`OsmanAhmedKhan/amalda-frontend`](https://github.com/OsmanAhmedKhan/amalda-frontend) · [`https://amaldalegal.pages.dev`](https://amaldalegal.pages.dev) |
| **Companion Frontend Notice** | [`amalda-frontend/DISCLAIMER.md`](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/DISCLAIMER.md) |
| **Repository Owner / Maintainer** | **Osman Ahmed Khan** (with repository contributors and affiliated team members) |
| **Notice Scope** | REST/SSE API endpoints (`/api/v1/*`), uploaded binaries, OCR/chunking outputs, vector queries, 14-field `JudgeDecision` payloads, cascade deletions, Docker/Render builds, and self-hosted forks |
| **Binding Effect** | Immediate upon deploying, calling, authenticating with, integrating, forking, or relying upon outputs from this repository or its hosted service |

---

## Table of Contents

<details open>
<summary><b>Expand / Collapse Full Legal Disclaimer & Liability Framework (15 Sections)</b></summary>

<br />

1. [Not Legal Advice](#1-not-legal-advice)
2. [No Attorney-Client Relationship & No Fiduciary Duty](#2-no-attorney-client-relationship--no-fiduciary-duty)
3. [Scope, Purpose & Key Definitions](#3-scope-purpose--key-definitions)
4. [Probabilistic AI, Verification Indicators & Empirical Error Envelope](#4-probabilistic-ai-verification-indicators--empirical-error-envelope)
5. [Ingestion, OCR, Retrieval, Streaming & Cascade Deletion Discrepancies](#5-ingestion-ocr-retrieval-streaming--cascade-deletion-discrepancies)
6. [Document Authorization, Confidentiality & User Responsibility](#6-document-authorization-confidentiality--user-responsibility)
7. [Third-Party Cloud Infrastructure & External Data Processing Notice](#7-third-party-cloud-infrastructure--external-data-processing-notice)
8. [Disclaimer of All Warranties ("As Is" & "As Available")](#8-disclaimer-of-all-warranties-as-is--as-available)
9. [Complete Assumption of Risk & Zero Liability](#9-complete-assumption-of-risk--zero-liability)
10. [Indemnification & Hold Harmless](#10-indemnification--hold-harmless)
11. [Jurisdictional Limitations & Mandatory Licensed Counsel Gate](#11-jurisdictional-limitations--mandatory-licensed-counsel-gate)
12. [Open-Source Forks, Self-Hosting & Operator Responsibilities](#12-open-source-forks-self-hosting--operator-responsibilities)
13. [Pre-Reliance Verification Checklist](#13-pre-reliance-verification-checklist)
14. [Severability, Precedence, Compliance Notice & Modifications](#14-severability-precedence-compliance-notice--modifications)
15. [Related Governance Documents & Official Contact](#15-related-governance-documents--official-contact)

</details>

---

<a id="1-not-legal-advice"></a>

## 1. Not Legal Advice

This backend engine (`amalda-backend`) and its companion frontend workspace (`amalda-frontend`) **do not** provide legal advice, legal counsel, statutory interpretation, regulatory certification, or formal legal representation of any kind. Nothing returned by `/api/v1/analyze`, streamed over `/api/v1/analyze/stream`, extracted from uploaded binaries, or surfaced in downstream clients constitutes the practice of law or an opinion on the legal validity, enforceability, compliance, or commercial adequacy of any contract, clause, transaction, or dispute.

All automated risk evaluations, verbatim citations, word-level tracked redlines, replacement clause suggestions, explainable diagnostics, and audit records generated by this engine are produced by probabilistic models and heuristic retrieval pipelines. They are provided **strictly for informational, analytical, and workflow-navigation purposes**, and are designed solely to **augment—never substitute for—independent professional review** by a qualified, licensed attorney.

### Output-by-Output Legal Characterization

| Engine Output / Payload Field | Schema / Pipeline Origin | What It Technically Represents | What It Explicitly Is **NOT** |
| :--- | :--- | :--- | :--- |
| **Risk Evaluations & Severity Scores** | `final_verdict`, `risk_level`, `risk_percentage`, `exposure_type`, `impact`, `likelihood` | Algorithmic heuristics synthesized from retrieved contract chunks and LLM prompts | A formal legal risk opinion, actuarial loss valuation, or underwriting determination |
| **Verbatim Citations & Source Chunks** | `original_text`, `sources` (`page_number`, `snippet`) | Best-effort substring extraction paired with chunk/page metadata indices | A certified transcript or guarantee that all operative, cross-referenced, or modifying clauses were retrieved |
| **Proposed Redlines & Alternatives** | `safe_alternative` | Model-generated candidate clause text drafted against extracted context | Attorney-drafted contract amendments, jurisdiction-validated boilerplate, or binding legal terms |
| **Explainable AI Diagnostics & Plans** | `xai_analysis`, `strategic_action_plan` | Structured natural-language commentary from the LangGraph adjudication tier | Actionable legal strategy, litigation advice, or binding negotiation directives |
| **Verification & Trust Gate States** | `confidence_score` (`0–100`), `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE` | Internal NLI prompt-check states between bounded model passes (`verifier_agent` $\rightarrow$ `trust_gate_node`) | Independent peer review, factual certification, regulatory sign-off, or malpractice protection |
| **Metadata & Governing Law Fields** | `metadata_parties`, `metadata_jurisdiction`, `metadata_governing_law` | Pattern-extracted metadata combined with normalized user profile defaults | A formal conflict-of-laws, venue, entity-verification, or jurisdictional compliance opinion |
| **Audit & History Records** | `QueryAudit`, `ChatMessage`, `DocumentMemory` | Operational telemetry and conversation snapshots persisted in PostgreSQL | A legally authoritative compliance ledger or tamper-evident court exhibit |

---

<a id="2-no-attorney-client-relationship--no-fiduciary-duty"></a>

## 2. No Attorney-Client Relationship & No Fiduciary Duty

Deploying, calling, integrating, forking, or interacting with this backend engine—including but not limited to:

- Authenticating with `X-API-Key` or Supabase JWT credentials against `/api/v1/*`;
- Uploading, parsing, OCR-rasterizing, embedding, or deleting documents via `/api/v1/documents/*`;
- Submitting analytical queries or SSE streams via `/api/v1/analyze` or `/api/v1/analyze/stream`;
- Triggering self-service account erasure via `/api/v1/account/me` or administrative cascades via `/api/v1/admin/*`;
- Opening GitHub issues, Pull Requests, or sending correspondence to the maintainers or contributors;

**does NOT establish an attorney-client relationship, co-counsel arrangement, legal agency, partnership, joint venture, or fiduciary duty** between you (or your organization) and the repository owner (**Osman Ahmed Khan**), repository contributors, maintainers, or affiliated team members.

Furthermore, payloads transmitted to this API or to external embedding/LLM providers integrated with this service are **not automatically protected by attorney-client privilege or legal work-product doctrine**. In many jurisdictions, sending confidential or privileged legal records to automated cloud APIs or third-party hosting tiers can weaken, jeopardize, or waive privilege claims. Always consult qualified counsel before transmitting privileged materials.

---

<a id="3-scope-purpose--key-definitions"></a>

## 3. Scope, Purpose & Key Definitions

For clarity and precision across this notice, the following definitions apply:

- **"Backend Engine"** refers to the `amalda-backend` codebase, FastAPI application (`main.py`), `/api/v1/*` routers, SQLAlchemy/Alembic models, `db_queue.py` worker, 9-format extractor registry, Tesseract OCR fallback, Supabase `pgvector` hybrid retrieval, 5-node LangGraph graph, `EnterpriseLLMGateway`, and any hosted deployment thereof, including [`https://amalda-backend.onrender.com`](https://amalda-backend.onrender.com).
- **"Frontend Workspace"** refers to the separate Next.js 16 web application (`amalda-frontend`) deployed on Cloudflare Workers at [`https://amaldalegal.pages.dev`](https://amaldalegal.pages.dev).
- **"Outputs"** refers collectively to all JSON responses, SSE events, 14-field `JudgeDecision` payloads, extracted chunks, confidence scores, Trust Gate tags, and persisted summaries returned by the Backend Engine.
- **"User"** refers to any individual, developer, legal reviewer, operator, service account, organization, or automated system calling, deploying, forking, or relying on the Backend Engine or its Outputs.
- **"Operators & Contributors"** refers to the repository owner (**Osman Ahmed Khan**), all named and unnamed code contributors, maintainers, documentation authors, and affiliated project team members.

### Strict Architectural Scope of the Backend

This Backend Engine functions exclusively as a **stateless ingestion, hybrid retrieval, multi-agent orchestration, and persistence API**. It does **not** perform independent legal adjudication against statutory reporters, does **not** warrant the accuracy of external LLM/embedding providers, and does **not** substitute for licensed legal counsel.

---

<a id="4-probabilistic-ai-verification-indicators--empirical-error-envelope"></a>

## 4. Probabilistic AI, Verification Indicators & Empirical Error Envelope

> [!WARNING]
> **NO SCORE, STATUS FLAG, OR "VERIFIED" STATE GUARANTEES LEGAL ACCURACY.**  
> AMALDA incorporates an adversarial Natural Language Inference (NLI) check (`verifier_agent`, bounded to a maximum of 2 passes) and a deterministic `trust_gate_node` calibration step. **These mechanisms are engineering safeguards—not legal certifications.** A response that passes the Verifier **can still omit a critical exception, misread cross-referenced definitions, overlook an addendum, or hallucinate legal nuance.**

To uphold research-level transparency, the table below summarizes the **actual documented error envelope** measured on the **N = 50 CUAD v1** commercial contract benchmark (`benchmarks/results/`):

| Engine Stage | Verified Benchmark Metric (N = 50 CUAD v1) | Observed Error / Limitation Gap | Practical Implication for API Consumers |
| :--- | :--- | :--- | :--- |
| **Hybrid Retrieval (`80/20` Weighted Clean RRF, K = 6)** | `96.0%` Hit@6 (`48 / 50`) | **`4.0%` (`2 / 50`) Retrieval Miss Rate** | An operative clause can fail to enter the Top-6 reasoning window and never appear in the response. |
| **Rank-1 Retrieval Precision** | `62.0%` Hit@1 (`0.7663` MRR@6) | **`38.0%` Not Ranked First** | Secondary chunks may outrank primary clauses; always inspect full contract evidence. |
| **Verbatim Quote Groundedness (Full Mode)** | `94.0%` (`47 / 50`) | **`6.0%` (`3 / 50`) Non-Verbatim Gap** | Quoted text in `original_text` or `sources` may contain minor wording drift or imperfect substring matching. |
| **Strict CUAD Ground-Truth Recall (Full Mode)** | `82.0%` (vs. `88.0%` without Verifier) | **`18.0%` Strict Substring Miss Rate** | Verification-driven rewrites can conservatively paraphrase literal contract language. |
| **Bounded 2-Pass NLI Verifier Loop** | `28.0%` active self-correction (`14 / 50`) | **Bounded at `attempts < 2`** | The Verifier audits against truncated evidence (`context[:3000]`), leaving clauses outside that window unverified. |
| **Trust Gate Calibration** | `98.0%` pass · `2.0%` warning (`1 / 50`) | **Deterministic `confidence_score = 50` Cap** | Unresolved 2-pass claims surface `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE`; passing states are not legal certifications. |
| **Multi-Format OCR Fallback** | `4 / 4` controlled test cases | **Real-world scans vary drastically** | Low contrast, skew, stamps, redactions, handwritten notes, or complex tables can introduce OCR errors. |
| **Benchmark Generalization Scope** | 14 CUAD v1 commercial categories | **Narrow Empirical Scope** | Benchmarks do not establish accuracy across arbitrary jurisdictions, non-English contracts, or statutory filings. |

---

<a id="5-ingestion-ocr-retrieval-streaming--cascade-deletion-discrepancies"></a>

## 5. Ingestion, OCR, Retrieval, Streaming & Cascade Deletion Discrepancies

Because `amalda-backend` runs as a stateless container on constrained compute and coordinates asynchronous external APIs, integrators must account for **operational failure modes**:

| Engine Subsystem | Potential Discrepancy / Technical Limitation | Recommended Mitigation |
| :--- | :--- | :--- |
| **Document Parsing & OCR (`ExtractorRegistry` / Tesseract)** | Scanned PDFs, TIFFs, OOXML archives, or tables may lose formatting, headers, footnotes, or handwritten markups during extraction or 300 DPI OCR. | Retain original binaries in private storage and verify critical figures directly against source files. |
| **Chunking & Anchor Retrieval** | Sliding-window chunking ($\approx 1,000$ chars, $\approx 200$ overlap) and anchor queries can split multi-clause definitions or miss nested annexes. | Cross-check answers against full-document context before acting on clause absence. |
| **Async Worker Queue (`db_queue.py`)** | Transient database pool contention, container restarts, or provider throttling can delay `PENDING` $\rightarrow$ `COMPLETED` transitions or mark jobs `PARTIAL`/`FAILED`. | Poll document statuses with backoff and surface non-completed states explicitly to users. |
| **Multi-Provider LLM Failover (`EnterpriseLLMGateway`)** | Rate-limit cooldowns (`HTTP 429`), auth circuit breakers, or upstream model changes can alter latency (`24.91 s` median, `40.56 s` mean) and phrasing across runs. | Set explicit client/proxy timeouts and treat LLM outputs as non-deterministic. |
| **SSE Streaming (`/api/v1/analyze/stream`)** | Reverse-proxy disconnects, Render timeouts, or client aborts can terminate streams before the `complete` event arrives. | Treat interrupted streams as incomplete; never persist or trust partial verdicts as final audits. |
| **Hard Cascade Deletions (`/api/v1/account/me`, `/admin/*`)** | Partial third-party API failures during multi-store erasure (Storage, `pgvector`, SQL, Auth) can require retry or operator reconciliation. | Verify deletion responses and monitor server logs for any cleanup warnings. |

---

<a id="6-document-authorization-confidentiality--user-responsibility"></a>

## 6. Document Authorization, Confidentiality & User Responsibility

Integrators and users bear **sole, exclusive, and non-delegable legal responsibility** for every document uploaded, indexed, queried, or erased through this API. By calling any endpoint in `amalda-backend`, you represent, warrant, and acknowledge that:

1. **Lawful Right & Authorization:** You hold all necessary rights, licenses, or consents to transmit, parse, embed, store, and process submitted documents.
2. **Confidentiality & Contractual Compliance:** Processing the document does not violate any NDA, confidentiality obligation, court order, privilege rule, export restriction, or IP license.
3. **Data Protection & Minimization:** You comply with applicable privacy and data-residency laws (including GDPR, DPDP, CCPA, and sector mandates) and redact unnecessary sensitive identifiers prior to upload when feasible.
4. **Credential & Tenant Stewardship:** You protect `API_KEY`, `SUPABASE_SECRET_KEY`, `DATABASE_URL`, and LLM provider keys, enforce `user_id` scoping in calling clients, and never expose server secrets in client bundles.
5. **Erasure Verification:** You are responsible for verifying account and document deletions across your own backups, caches, and downstream systems.

---

<a id="7-third-party-cloud-infrastructure--external-data-processing-notice"></a>

## 7. Third-Party Cloud Infrastructure & External Data Processing Notice

AMALDA operates across decoupled cloud services. **Document text, embeddings, and prompts traverse external infrastructure** governed by each provider's terms, privacy policies, and regional controls:

| Infrastructure Layer | External Provider / Service | Technical Role in Pipeline | Independent Control Boundary |
| :--- | :--- | :--- | :--- |
| **Backend Compute Tier** | Render (Stateless Docker) | Hosts FastAPI service, ingestion worker, OCR, and LangGraph runtime | Subject to Render container scheduling, 512 MB RAM limits, and outages |
| **Identity, DB, Vectors & Storage** | Supabase Cloud | Manages Auth JWKS/Admin API, PostgreSQL + RLS, `pgvector`, and Private Storage | Subject to Supabase availability, regional storage, and connection pools |
| **Dense Cloud Embeddings** | Google (`gemini-embedding-001`) | Generates 768-dim vector embeddings over HTTPS | Chunk text is transmitted externally to Google embedding endpoints |
| **Multi-Provider LLM Failover** | `EnterpriseLLMGateway` (Groq, Gemini, OpenRouter, Cloudflare AI) | Executes multi-agent reasoning, redlining, and NLI verification | Prompts and contract excerpts are routed across configured API tiers |
| **Frontend BFF Tier** | Cloudflare Workers (`amalda-frontend`) | Authenticates user sessions and proxies `/api/v1/*` calls | Subject to Cloudflare Worker limits and edge routing |

Operators & Contributors make **no** warranty regarding third-party uptime, SOC 2 / ISO 27001 / HIPAA / FedRAMP certification, data residency guarantees, or freedom from upstream API rate limits and model changes.

---

<a id="8-disclaimer-of-all-warranties-as-is--as-available"></a>

## 8. Disclaimer of All Warranties ("As Is" & "As Available")

TO THE MAXIMUM EXTENT PERMITTED BY APPLICABLE LAW, **AMALDA BACKEND** (`amalda-backend`), ALL SOURCE CODE, API ENDPOINTS, EXTRACTION PIPELINES, AGENT GRAPHS, DOCUMENTATION, BENCHMARK ARTIFACTS, AND GENERATED OUTPUTS ARE PROVIDED **"AS IS"**, **"WITH ALL FAULTS"**, AND **"AS AVAILABLE"**, WITHOUT WARRANTY, REPRESENTATION, OR CONDITION OF ANY KIND—EXPRESS, IMPLIED, STATUTORY, OR OTHERWISE.

THE REPOSITORY OWNER (**OSMAN AHMED KHAN**), CONTRIBUTORS, AND AFFILIATED TEAM MEMBERS **EXPRESSLY DISCLAIM ALL IMPLIED WARRANTIES**, INCLUDING MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, ACCURACY, COMPLETENESS, NON-INFRINGEMENT, AND UNINTERRUPTED OR ERROR-FREE OPERATION.

---

<a id="9-complete-assumption-of-risk--zero-liability"></a>

## 9. Complete Assumption of Risk & Zero Liability

> [!CAUTION]
> **TO THE FULLEST EXTENT PERMITTED BY APPLICABLE LAW, YOU EXPRESSLY ASSUME ALL RISK** associated with deploying, integrating, modifying, or relying upon **AMALDA Backend** and any Output produced by this engine.

By utilizing this software, you explicitly acknowledge and agree that **the repository owner (Osman Ahmed Khan), contributors, and affiliated team members assume ZERO liability**—in contract, tort (including negligence), strict liability, or any other theory—for:

- **Legal & Commercial Actions:** Legal interpretations, decisions, contract executions, negotiations, filings, or omissions taken based on the software's output.
- **Analytical, Retrieval & AI Failures:** Missed clauses, OCR errors, retrieval misses, non-verbatim quotes, paraphrasing drift, or AI-generated hallucinations, **regardless of** `verifier_agent`, `trust_gate_node`, benchmark scores, or confidence indicators.
- **Damages & Outages:** Any direct, indirect, incidental, special, exemplary, punitive, or consequential damages—including lost profits, data loss, downtime, rate-limit failures, or regulatory penalties—arising from the use of, or inability to use, this tool in a legal, corporate, or compliance context.

Where mandatory law prohibits total exclusion of certain liabilities, liability is limited to the maximum extent permitted by law (and **$0.00** for free/open-source use).

---

<a id="10-indemnification--hold-harmless"></a>

## 10. Indemnification & Hold Harmless

To the maximum extent permitted by applicable law, you agree to defend, indemnify, and hold harmless **Osman Ahmed Khan**, repository contributors, maintainers, and affiliated team members from and against any claims, demands, regulatory inquiries, losses, damages, liabilities, and reasonable legal expenses arising out of unauthorized document uploads, confidentiality/privilege breaches, misrepresentation of outputs as legal advice, or your operation of modified or self-hosted deployments.

---

<a id="11-jurisdictional-limitations--mandatory-licensed-counsel-gate"></a>

## 11. Jurisdictional Limitations & Mandatory Licensed Counsel Gate

Contract enforceability, statutory remedies, limitation caps, indemnities, and privacy obligations vary sharply across jurisdictions and evolve over time. Automated prompts and profile defaults do **not** replace current statutory research or local bar-admitted counsel.

```mermaid
flowchart TB
    A["1. Authenticated Ingress (/api/v1/documents/upload)"] --> B["2. 9-Format Extraction, OCR & pgvector RRF Indexing"]
    B --> C["3. 5-Node LangGraph + Verifier + Trust Gate Output"]
    C --> D{"4. Mandatory Human-in-the-Loop Gate<br/>Independent Licensed Counsel Review"}
    D -->|"Verified Against Source & Law"| E["5. Authorized Execution or Reliance"]
    D -->|"Gaps or Ambiguity"| F["Manual Redraft & Native File Audit"]
    F --> D
```

---

<a id="12-open-source-forks-self-hosting--operator-responsibilities"></a>

## 12. Open-Source Forks, Self-Hosting & Operator Responsibilities

Operators who fork, customize, or self-host `amalda-backend` under the MIT License are independently responsible for:

1. Preserving this `DISCLAIMER.md`, MIT License attribution, and non-legal-advice disclosures.
2. Keeping `API_KEY`, `DATABASE_URL`, `SUPABASE_SECRET_KEY`, and LLM keys strictly server-side with `ENVIRONMENT=production` and exact-origin CORS.
3. Enforcing Supabase RLS policies (`auth.uid()`), JWT issuer/expiry validation, rate limits, and daily AI quotas.
4. Establishing operator-specific DPAs, retention schedules, backup/restore drills, and incident response plans.

---

<a id="13-pre-reliance-verification-checklist"></a>

## 13. Pre-Reliance Verification Checklist

- [ ] Lawful right and consent verified before uploading or indexing any document.
- [ ] Original binary/contract inspected outside the viewer for schedules, annexes, signatures, and markups.
- [ ] Verbatim quotes, dates, caps, and citations cross-checked against the source text.
- [ ] `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE` flags and `confidence_score` values reviewed (and passing states still audited).
- [ ] Suggested `safe_alternative` redlines reviewed by licensed counsel before adoption.
- [ ] Streamed/cached responses verified as complete and current.
- [ ] Independent licensed counsel sign-off obtained prior to contract execution or legal reliance.

---

<a id="14-severability-precedence-compliance-notice--modifications"></a>

## 14. Severability, Precedence, Compliance Notice & Modifications

- **Precedence:** This notice complements—and does not limit—the **[AMALDA Frontend Legal Disclaimer](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/DISCLAIMER.md)**, the MIT [`LICENSE`](./LICENSE), and public `/terms`, `/privacy`, and `/disclaimer` routes.
- **No Regulatory Certification:** Nothing in this repository certifies compliance with unauthorized-practice-of-law rules, GDPR, DPDP, HIPAA, SOC 2, or ISO 27001.
- **Severability & Updates:** Invalid provisions are severed to the minimum extent required by law; this disclaimer may be updated at any time without prior notice.

---

<a id="15-related-governance-documents--official-contact"></a>

## 15. Related Governance Documents & Official Contact

| Document / Resource | Link | Scope |
| :--- | :--- | :--- |
| **Backend Repository Overview (`README.md`)** | [`./README.md`](./README.md) | Architecture, CUAD v1 ($N=50$) benchmarks, security, API & deployment |
| **Backend Contributing Guide (`CONTRIBUTING.md`)** | [`./CONTRIBUTING.md`](./CONTRIBUTING.md) | Branching, Python 3.12+ typing, RLS, Bandit & PR standards |
| **Security Policy (`SECURITY.md`)** | [`./SECURITY.md`](./SECURITY.md) | Vulnerability reporting & security controls |
| **Frontend Legal Disclaimer (`DISCLAIMER.md`)** | [`amalda-frontend/DISCLAIMER.md`](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/DISCLAIMER.md) | Next.js 16 workspace, viewer, redline UI & export disclaimer |
| **Frontend Repository** | [`OsmanAhmedKhan/amalda-frontend`](https://github.com/OsmanAhmedKhan/amalda-frontend) | Edge workspace, BFF proxies & Cloudflare Workers config |
| **Live Production Frontend** | [`amaldalegal.pages.dev`](https://amaldalegal.pages.dev) | Hosted workspace & public legal notices |

> [!IMPORTANT]
> **Final compliance, legal validity, and risk assessment remain the sole responsibility of the user.** Always consult a qualified, licensed attorney in the appropriate jurisdiction before executing any contract or making legal decisions.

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