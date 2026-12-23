<div align="center">

<img src="https://amaldalegal.pages.dev/icon.svg" alt="AMALDA Legal" width="72" height="72" />

# Project Governance & Maintainers

### AMALDA Backend Engine (`amalda-backend`)

*Adaptive Multi-Agent Legal Document Analysis — Stateless FastAPI, Hybrid RRF & LangGraph Core*

<p align="center">
  <a href="https://amalda-backend.onrender.com/health"><img src="https://img.shields.io/badge/Backend_Service-amalda--backend.onrender.com-000000?style=for-the-badge&logo=fastapi&logoColor=white" alt="Backend Service" /></a>
  <a href="https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/MAINTAINERS.md"><img src="https://img.shields.io/badge/Frontend_Governance-amalda--frontend-24292F?style=for-the-badge&logo=github&logoColor=white" alt="Frontend Governance" /></a>
  <a href="https://amaldalegal.pages.dev"><img src="https://img.shields.io/badge/Live_Workspace-amaldalegal.pages.dev-008800?style=for-the-badge&logo=cloudflare&logoColor=white" alt="Live Workspace" /></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Document-MAINTAINERS.md-111111?style=flat-square" alt="Document: MAINTAINERS.md" />
  <img src="https://img.shields.io/badge/Governance_Model-Subsystem_Delegated_Core-000000?style=flat-square" alt="Subsystem Delegated Core" />
  <img src="https://img.shields.io/badge/Core_Maintainers-3_Active-008800?style=flat-square" alt="3 Active Core Maintainers" />
  <img src="https://img.shields.io/badge/Runtime-FastAPI_%2B_Render_Docker-009688?style=flat-square" alt="FastAPI + Render Docker" />
  <img src="https://img.shields.io/badge/License-MIT-333333?style=flat-square" alt="License: MIT" />
</p>

<p align="center">
  <a href="#1-governance-charter--architectural-mandate">Charter</a> &nbsp;·&nbsp;
  <a href="#2-core-maintainers">Core Maintainers</a> &nbsp;·&nbsp;
  <a href="#3-subsystem-ownership--raci-matrix">RACI Matrix</a> &nbsp;·&nbsp;
  <a href="#4-cross-repository-alignment--contract-synchronization">Cross-Repo Sync</a> &nbsp;·&nbsp;
  <a href="#5-decision-making-framework--change-control">Change Control</a> &nbsp;·&nbsp;
  <a href="#6-production-releases-environment-parity--secret-stewardship">Releases & Secrets</a> &nbsp;·&nbsp;
  <a href="#8-security-escalation--incident-governance">Security Governance</a>
</p>

</div>

---

> [!NOTE]
> **Scope of Governance:** The **AMALDA Backend Engine** (`amalda-backend`, deployed at `https://amalda-backend.onrender.com`) is governed and maintained by the core engineering group documented below. Architectural decisions, repository commit access, pull request approvals, secret custody, and stateless container deployment lifecycles are delegated across defined subsystem boundaries to guarantee operational resilience, zero-trust security, and strict cross-repository alignment with the frontend workspace.

> [!IMPORTANT]
> **Companion Frontend Workspace Governance:**  
> For subsystem ownership covering the Next.js 16 workspace, Cloudflare Workers (`@opennextjs/cloudflare`) edge bundling, BFF proxy routes, and in-browser PDF/redline interfaces, refer to the **[AMALDA Frontend Maintainers & Governance Guide](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/MAINTAINERS.md)**.

---

## Document Control & Governance Metadata

| Attribute | Specification |
| :--- | :--- |
| **Document Identifier** | `AMALDA-BE-GOVERNANCE-MAINTAINERS` |
| **Covered Repository** | **AMALDA Backend Engine** (`amalda-backend`) |
| **Production Service URL** | [`https://amalda-backend.onrender.com`](https://amalda-backend.onrender.com) · Health: [`/health`](https://amalda-backend.onrender.com/health) |
| **Companion Frontend Repository** | [`OsmanAhmedKhan/amalda-frontend`](https://github.com/OsmanAhmedKhan/amalda-frontend#readme) · [`https://amaldalegal.pages.dev`](https://amaldalegal.pages.dev) |
| **Companion Frontend Governance** | [`amalda-frontend/MAINTAINERS.md`](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/MAINTAINERS.md) |
| **Governance Architecture** | Subsystem-Delegated Core Maintainer Model with Principal Architect Final Sign-Off |
| **Active Core Maintainers** | **3** (`Osman Ahmed Khan`, `Mohammed Khaja Pasha`, `Narla Gopikrishna`) |
| **Mandatory Verification Gate** | `pytest` · `bandit -r app main.py` (`0 High / 0 Medium`) · `uvicorn main:app` (`/health` `200 OK`) |
| **Associated Standards** | [`CONTRIBUTING.md`](./CONTRIBUTING.md) · [`DISCLAIMER.md`](./DISCLAIMER.md) · [`SECURITY.md`](./SECURITY.md) · [`LICENSE`](./LICENSE) |

---

## Table of Contents

<details open>
<summary><b>Expand / Collapse Complete Governance & Maintainers Specification (10 Sections)</b></summary>

<br />

1. [Governance Charter & Architectural Mandate](#1-governance-charter--architectural-mandate)
2. [Core Maintainers](#2-core-maintainers)
   - [2.1 Executive Maintainer Directory](#21-executive-maintainer-directory)
   - [2.2 Osman Ahmed Khan — Principal Systems Architect & Engineering Lead](#22-osman-ahmed-khan--principal-systems-architect--engineering-lead)
   - [2.3 Mohammed Khaja Pasha — Backend Infrastructure Engineer](#23-mohammed-khaja-pasha--backend-infrastructure-engineer)
   - [2.4 Narla Gopikrishna — Client Systems Architect](#24-narla-gopikrishna--client-systems-architect)
3. [Subsystem Ownership & RACI Matrix](#3-subsystem-ownership--raci-matrix)
   - [3.1 Directory-Level Code Ownership Map](#31-directory-level-code-ownership-map)
   - [3.2 Subsystem RACI Accountability Matrix](#32-subsystem-raci-accountability-matrix)
4. [Cross-Repository Alignment & Contract Synchronization](#4-cross-repository-alignment--contract-synchronization)
5. [Decision-Making Framework & Change Control](#5-decision-making-framework--change-control)
   - [5.1 Three-Tier Governance Approval Matrix](#51-three-tier-governance-approval-matrix)
   - [5.2 Mandatory Pull Request Verification Pipeline](#52-mandatory-pull-request-verification-pipeline)
6. [Production Releases, Environment Parity & Secret Stewardship](#6-production-releases-environment-parity--secret-stewardship)
7. [Communication, Issue Triage & Review SLAs](#7-communication-issue-triage--review-slas)
8. [Security Escalation & Incident Governance](#8-security-escalation--incident-governance)
9. [Maintainer Lifecycle, Onboarding & Continuity Policy](#9-maintainer-lifecycle-onboarding--continuity-policy)
10. [Companion Governance Documents & Repository Index](#10-companion-governance-documents--repository-index)

</details>

---

<a id="1-governance-charter--architectural-mandate"></a>

## 1. Governance Charter & Architectural Mandate

AMALDA operates at the intersection of confidential commercial contract review, distributed three-cloud infrastructure (Render Docker, Supabase Cloud, Cloudflare Workers), and multi-agent AI adjudication. Uncoordinated changes to retrieval adapters, worker queues, authentication guards, or RLS migrations can silently break tenant isolation, corrupt vector embeddings, or cause `502`/`500` outages across live clients.

Accordingly, repository governance for `amalda-backend` is structured around **five non-negotiable operational principles**:

1. **Explicit Subsystem Accountability:** Every backend boundary—from `app/core/security.py` and `app/db/models.py` to `app/retrieval/`, `app/agents/`, and `app/workers/db_queue.py`—has a clearly named primary owner responsible for review integrity.
2. **Zero-Trust Secret Stewardship:** Access to production credentials (`API_KEY`, `DATABASE_URL`, `SUPABASE_SECRET_KEY`, LLM provider keys) and Render deployment triggers is restricted on a least-privilege basis to authorized maintainers.
3. **Cross-Repository Contract Discipline:** No breaking change to REST routes, `X-API-Key` auth headers, Supabase JWT claims, tenant `user_id` scoping, or SSE (`text/event-stream`) schemas may merge without synchronized review against `amalda-frontend`.
4. **Verification-Gated Quality:** Commit access never bypasses static analysis or verification. Changes targeting `main` must uphold Python 3.12+ typing, Pydantic v2 bounds, Supabase RLS parity, and Bandit zero-High/zero-Medium checks.
5. **Empirical & Legal Transparency:** Maintainers preserve `DISCLAIMER.md`, `SECURITY.md`, and accurate reporting of the CUAD v1 ($N = 50$) evaluation boundaries.

---

<a id="2-core-maintainers"></a>

## 2. Core Maintainers

<a id="21-executive-maintainer-directory"></a>

### 2.1 Executive Maintainer Directory

| Maintainer | Engineering Title | Primary Governance Domain | GitHub | LinkedIn |
| :--- | :--- | :--- | :---: | :---: |
| **Osman Ahmed Khan** | Principal Systems Architect & Engineering Lead | Three-Cloud Architecture, 5-Node LangGraph & NLI Verifier, 80/20 Weighted Clean RRF, LLM Failover & Release Governance | [@OsmanAhmedKhan](https://github.com/OsmanAhmedKhan) | [LinkedIn](https://www.linkedin.com/in/osman-ahmedkhan) |
| **Mohammed Khaja Pasha** | Backend Infrastructure Engineer | Supabase PostgreSQL/`pgvector` & Storage, SQLAlchemy/Alembic Migrations, `db_queue.py` Workers, RLS & Ingress Security | [@khajubhai2005](https://github.com/khajubhai2005) | [LinkedIn](https://www.linkedin.com/in/mohammed-khaja-pasha-78762528b/) |
| **Narla Gopikrishna** | Client Systems Architect | Next.js 16 Frontend Workspace, BFF Proxy Alignment, SSE Streaming State Sync & In-Browser PDF Viewer | [@Gopi-13-svg](https://github.com/Gopi-13-svg) | [LinkedIn](https://www.linkedin.com/in/narla-gopikrishna-5b760738a/) |

---

<a id="22-osman-ahmed-khan--principal-systems-architect--engineering-lead"></a>

### 2.2 Osman Ahmed Khan — Principal Systems Architect & Engineering Lead

- **Engineering Title:** Principal Systems Architect & Engineering Lead
- **Governance Authority:** Repository Owner · Final Architectural & Security Sign-Off · Production Release & Policy Custodian
- **Subsystem Ownership:**
  - Directs the holistic three-cloud system architecture linking `amalda-backend` (`https://amalda-backend.onrender.com`) with `amalda-frontend` (`https://amaldalegal.pages.dev`).
  - Designs and maintains the **5-node LangGraph multi-agent reasoning core** (`clause_agent`, `risk_agent`, `judge_agent`, `verifier_agent`, `trust_gate_node`) and bounded 2-pass NLI verification loop.
  - Engineers the **80/20 Weighted Clean RRF hybrid retrieval pipeline** (`Supabase pgvector` cosine `<=>` + stop-word-filtered `BM25Okapi`) and CUAD v1 (N = 50) evaluation benchmarks.
  - Manages **adaptive multi-provider LLM failover routing** (`EnterpriseLLMGateway` across Groq, Gemini, OpenRouter, and Cloudflare Workers AI) and OWASP LLM prompt-injection framing.
  - Owns repository governance documents (`MAINTAINERS.md`, `CONTRIBUTING.md`, `DISCLAIMER.md`, `SECURITY.md`, `LICENSE`) and final production sign-off.
- **Professional Profiles:** [GitHub (`@OsmanAhmedKhan`)](https://github.com/OsmanAhmedKhan) | [LinkedIn](https://www.linkedin.com/in/osman-ahmedkhan)

---

<a id="23-mohammed-khaja-pasha--backend-infrastructure-engineer"></a>

### 2.3 Mohammed Khaja Pasha — Backend Infrastructure Engineer

- **Engineering Title:** Backend Infrastructure Engineer
- **Governance Authority:** Persistence, Queue & Ingress Security Reviewer · Environment Parity Custodian
- **Subsystem Ownership:**
  - Engineers and maintains the **cloud persistence layer** utilizing Supabase PostgreSQL (`pgvector`) and Private Object Storage.
  - Manages **schema migration lifecycles** with SQLAlchemy and Alembic, and maintains Supabase Row Level Security (RLS) policy parity across all tables.
  - Builds and hardens **fault-tolerant asynchronous document ingestion queues** (`app/workers/db_queue.py`) and 9-format extraction/OCR pipelines within Render's 512 MB RAM budget.
  - Enforces **constant-time API ingress security** (`hmac.compare_digest`), Supabase JWKS JWT validation, per-account rate limiting, and atomic GDPR/DPDP account erasure (`/api/v1/account/me`).
- **Professional Profiles:** [GitHub (`@khajubhai2005`)](https://github.com/khajubhai2005) | [LinkedIn](https://www.linkedin.com/in/mohammed-khaja-pasha-78762528b/)

---

<a id="24-narla-gopikrishna--client-systems-architect"></a>

### 2.4 Narla Gopikrishna — Client Systems Architect

- **Engineering Title:** Client Systems Architect
- **Governance Authority:** Frontend Contract & Streaming Alignment Reviewer · Edge Delivery Liaison
- **Subsystem Ownership:**
  - Architects and optimizes the **Next.js 16 (App Router) client-side workspace** on Cloudflare Workers (`amalda-frontend`).
  - Implements and verifies **strictly typed BFF proxy routes** and **SSE streaming state synchronization** (`/api/v1/analyze/stream`) against backend Pydantic v2 payloads.
  - Delivers the side-by-side **in-browser PDF and multi-format adjudication interface**, ensuring backend chunk endpoints and binary streams match client rendering expectations.
- **Professional Profiles:** [GitHub (`@Gopi-13-svg`)](https://github.com/Gopi-13-svg) | [LinkedIn](https://www.linkedin.com/in/narla-gopikrishna-5b760738a/)

---

<a id="3-subsystem-ownership--raci-matrix"></a>

## 3. Subsystem Ownership & RACI Matrix

<a id="31-directory-level-code-ownership-map"></a>

### 3.1 Directory-Level Code Ownership Map

| Repository Path / Module | Primary Owner | Secondary / Co-Reviewer | Governance Focus |
| :--- | :--- | :--- | :--- |
| `main.py` & `render.yaml` / `Dockerfile` | **Osman Ahmed Khan** | Mohammed Khaja Pasha | Lifespan, CORS, security headers, `/docs` lockdown, 512 MB container |
| `app/agents/**` | **Osman Ahmed Khan** | Mohammed Khaja Pasha | 5-node LangGraph graph, NLI verifier, Trust Gate, prompt defense |
| `app/retrieval/**` & `benchmarks/**` | **Osman Ahmed Khan** | Mohammed Khaja Pasha | 80/20 Weighted Clean RRF, `pgvector` search, CUAD v1 proofs |
| `app/core/security.py` & `app/core/rate_limit.py` | **Mohammed Khaja Pasha** | Osman Ahmed Khan | Constant-time `X-API-Key`, JWKS JWT checks, rate limits & quotas |
| `app/db/**` & `alembic/**` | **Mohammed Khaja Pasha** | Osman Ahmed Khan | SQLAlchemy models, migrations, Supabase RLS policy parity |
| `app/workers/**` & `app/parsers/**` | **Mohammed Khaja Pasha** | Osman Ahmed Khan | `db_queue.py`, 9-format extraction, Tesseract OCR, ZIP-bomb guards |
| `app/api/v1/endpoints/account.py` & `admin.py` | **Mohammed Khaja Pasha** | Osman Ahmed Khan | GDPR/DPDP cascade erasure & root admin hard-delete guards |
| `app/api/v1/endpoints/analysis.py` | **Osman Ahmed Khan** | Narla Gopikrishna | `/analyze`, `/analyze/stream` SSE contract, Pydantic validation |
| `app/services/**` | **Osman Ahmed Khan** | Mohammed Khaja Pasha | `EnterpriseLLMGateway` failover & dual-tier conversation memory |
| `README.md`, `CONTRIBUTING.md`, `DISCLAIMER.md`, `SECURITY.md`, `LICENSE`, `MAINTAINERS.md` | **Osman Ahmed Khan** | All Core Maintainers | Governance policies, legal notices & cross-repo documentation |

<a id="32-subsystem-raci-accountability-matrix"></a>

### 3.2 Subsystem RACI Accountability Matrix

> **Legend:** **R** = Responsible (Executes & Reviews) · **A** = Accountable (Final Approver) · **C** = Consulted (Mandatory Technical Input) · **I** = Informed (Notified Upon Merge/Release)

| Operational Domain | Osman Ahmed Khan | Mohammed Khaja Pasha | Narla Gopikrishna |
| :--- | :---: | :---: | :---: |
| **Three-Cloud Architecture & Agent Topology** | **A / R** | **C** | **I** |
| **80/20 Hybrid RRF & CUAD v1 Benchmarks** | **A / R** | **C** | **I** |
| **Supabase PostgreSQL, RLS & Alembic Migrations** | **A** | **R** | **I** |
| **Async Queue (`db_queue.py`), OCR & Storage** | **A** | **R** | **I** |
| **Auth, Rate Limiting & GDPR Account Erasure** | **A** | **R** | **C** |
| **SSE Streaming & `JudgeDecision` Schema** | **A / R** | **C** | **C** |
| **Render Docker Env Parity & Secret Rotation** | **A** | **R** | **I** |
| **Governance, Releases & Legal Disclaimers** | **A / R** | **C** | **C** |

---

<a id="4-cross-repository-alignment--contract-synchronization"></a>

## 4. Cross-Repository Alignment & Contract Synchronization

Because `amalda-backend` and [`amalda-frontend`](https://github.com/OsmanAhmedKhan/amalda-frontend#readme) deploy independently across Render Docker and Cloudflare Workers, breaking API or streaming changes must be coordinated before release.

```mermaid
flowchart TB
    A["Proposed Backend Change<br/>(Endpoint · Auth · SSE Event · Schema)"] --> B{"Affects Frontend BFF?"}
    B -->|"Internal Worker / Parser / Benchmark"| C["Backend PR Review<br/>Primary Owner + Security Gate"]
    B -->|"Yes — Shared Contract"| D["Dual-Repo Review<br/>Osman Ahmed Khan + Mohammed Khaja Pasha + Narla Gopikrishna"]
    D --> E["1. Verify Pydantic v2 & Auth Rules"]
    E --> F["2. Run pytest & bandit -r app main.py"]
    F --> G["3. Sync Frontend BFF & Types in amalda-frontend"]
    G --> H["4. Deploy Backend (Backward-Compatible) -> Frontend"]
```

### Shared Interface Boundaries & Required Reviewers

| Shared Interface Boundary | Backend Touchpoints | Frontend Touchpoints (`amalda-frontend`) | Required Reviewers |
| :--- | :--- | :--- | :--- |
| **Service-to-Service Auth** | `app/core/security.py` (`API_KEY`) | `AMALDA_BACKEND_API_KEY`, `X-API-Key` header | Mohammed Khaja Pasha + Osman Ahmed Khan |
| **Tenant Scoping & JWT** | `get_current_user`, `WHERE user_id = %s` | Supabase SSR session, `/analyze/[slug]` | Mohammed Khaja Pasha + Osman Ahmed Khan |
| **SSE Analysis Stream** | `app/api/v1/endpoints/analysis.py` | `/api/analyze/stream`, audit card types | Osman Ahmed Khan + Narla Gopikrishna |
| **Account Erasure** | `DELETE /api/v1/account/me` | `/settings` Danger Zone (`deleteMyAccount`) | Mohammed Khaja Pasha + Osman Ahmed Khan |

---

<a id="5-decision-making-framework--change-control"></a>

## 5. Decision-Making Framework & Change Control

<a id="51-three-tier-governance-approval-matrix"></a>

### 5.1 Three-Tier Governance Approval Matrix

| Change Tier | Scope of Changes | Required Approvals | Tie-Breaking / Final Authority |
| :--- | :--- | :--- | :--- |
| **Tier 1 — Routine & Scoped** | Docs, benchmarks, minor logging, non-breaking parser tweaks | 1 Core Maintainer | Primary Subsystem Owner |
| **Tier 2 — Architectural & Functional** | Retrieval tuning, worker queue updates, new `/api/v1` fields, Alembic migrations | 2 Core Maintainers (Owner + Principal Architect) | Osman Ahmed Khan |
| **Tier 3 — Security, Auth & Destructive** | `security.py`, CORS, `/docs` lockdown, RLS policies, cascade deletes, LLM failover | Full Core Maintainer Consensus (or emergency Principal + Infra sign-off) | Osman Ahmed Khan |

<a id="52-mandatory-pull-request-verification-pipeline"></a>

### 5.2 Mandatory Pull Request Verification Pipeline

```bash
# 1. Automated test suite
pytest

# 2. Static security scan (must report 0 High and 0 Medium issues)
bandit -r app main.py

# 3. ASGI startup & liveness verification
uvicorn main:app --host 0.0.0.0 --port 8000
```

---

<a id="6-production-releases-environment-parity--secret-stewardship"></a>

## 6. Production Releases, Environment Parity & Secret Stewardship

Production releases to `https://amalda-backend.onrender.com` are gated by **Osman Ahmed Khan** and **Mohammed Khaja Pasha**.

| Variable / Secret | Scope | Authorized Custodians | Parity Requirement |
| :--- | :---: | :--- | :--- |
| **`ENVIRONMENT`** | Runtime | Osman Ahmed Khan · Mohammed Khaja Pasha | `production` on Render; `development` locally for `/docs` |
| **`API_KEY`** | Secret | Osman Ahmed Khan · Mohammed Khaja Pasha | Matches `AMALDA_BACKEND_API_KEY` on Cloudflare Workers |
| **`ALLOWED_ORIGINS`** | Config | Osman Ahmed Khan · Mohammed Khaja Pasha | Exact allowlist (`https://amaldalegal.pages.dev`), no `*` |
| **`DATABASE_URL` & `SUPABASE_SECRET_KEY`** | Secret | Osman Ahmed Khan · Mohammed Khaja Pasha | Pooled Supabase Postgres + RLS + Private Storage |
| **`GEMINI_API_KEY`, `GROQ_API_KEY*`, `OPENROUTER_API_KEY`, `CLOUDFLARE_API_KEY`** | Secret | Osman Ahmed Khan · Mohammed Khaja Pasha | Hard spending caps / budget alerts configured per provider |

---

<a id="7-communication-issue-triage--review-slas"></a>

## 7. Communication, Issue Triage & Review SLAs

| Event / Submission Type | Primary Triage Owner | Target Initial Response | Resolution Workflow |
| :--- | :--- | :---: | :--- |
| **Security Vulnerability / Key Leak** | Osman Ahmed Khan + Mohammed Khaja Pasha | Immediate / `< 24 hours` | Private triage, key rotation, log audit, hotfix |
| **Render Outage / `500` Spike / DB Pool Issue** | Mohammed Khaja Pasha + Osman Ahmed Khan | `< 24 hours` | Inspect Render logs, verify Supabase RLS/pool, redeploy |
| **SSE / Schema Mismatch with Frontend** | Osman Ahmed Khan + Narla Gopikrishna | `2–3 business days` | Coordinate Pydantic v2 & TypeScript contract sync |
| **Standard Feature / Docs PR** | Designated Subsystem Owner | `3–5 business days` | Review against `CONTRIBUTING.md` & Bandit checks |

---

<a id="8-security-escalation--incident-governance"></a>

## 8. Security Escalation & Incident Governance

> [!CAUTION]
> **Do NOT report vulnerabilities, auth bypasses, or leaked secrets in public GitHub Issues or Pull Requests.**

1. **Private Reporting:** Contact **Osman Ahmed Khan** (`osmanahkhan@gmail.com`) or use [`https://amaldalegal.pages.dev/.well-known/security.txt`](https://amaldalegal.pages.dev/.well-known/security.txt).
2. **Containment:** Revoke exposed API/LLM/Supabase keys immediately, rotate `API_KEY` on Render and `AMALDA_BACKEND_API_KEY` on Cloudflare Workers together, audit logs, and redeploy.

---

<a id="9-maintainer-lifecycle-onboarding--continuity-policy"></a>

## 9. Maintainer Lifecycle, Onboarding & Continuity Policy

- **Nomination:** Contributors with sustained, security-compliant PRs may be nominated by any Core Maintainer and approved by core consensus plus Principal Systems Architect sign-off.
- **Scoped Access:** New maintainers start with subsystem-scoped reviews before receiving secret custody or production deploy privileges.
- **Emeritus Status:** Departing maintainers retain historical attribution as *Maintainer Emeritus* with production secrets revoked.

---

<a id="10-companion-governance-documents--repository-index"></a>

## 10. Companion Governance Documents & Repository Index

| Document / Resource | Link | Scope |
| :--- | :--- | :--- |
| **Backend README** | [`./README.md`](./README.md) | Architecture, CUAD v1 ($N=50$) benchmarks, API & deployment |
| **Backend Contributing Guide** | [`./CONTRIBUTING.md`](./CONTRIBUTING.md) | Branching, Python 3.12+ typing, RLS, Bandit & PR rules |
| **Backend Legal Disclaimer** | [`./DISCLAIMER.md`](./DISCLAIMER.md) | Not-legal-advice notice, error envelope & zero liability |
| **Security Policy** | [`./SECURITY.md`](./SECURITY.md) | Vulnerability disclosure & security controls |
| **MIT License** | [`./LICENSE`](./LICENSE) | Open-source license, SBOM & citation guidelines |
| **Frontend Governance** | [`amalda-frontend/MAINTAINERS.md`](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/MAINTAINERS.md) | Next.js 16 workspace ownership & Cloudflare release rules |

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