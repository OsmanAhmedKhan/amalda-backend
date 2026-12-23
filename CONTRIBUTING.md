<div align="center">

<img src="https://amaldalegal.pages.dev/icon.svg" alt="AMALDA Legal" width="72" height="72" />

# Contributing to AMALDA Legal — Backend

### Enterprise Engineering Standards, Security Protocols & Verification Workflow

*Governance and contribution guidelines for the stateless Python 3.12, FastAPI, LangGraph, and Supabase `pgvector` legal document analysis engine (`https://amalda-backend.onrender.com`).*

<p align="center">
  <a href="https://amaldalegal.pages.dev"><img src="https://img.shields.io/badge/Live_Workspace-amaldalegal.pages.dev-000000?style=for-the-badge&logo=cloudflarepages&logoColor=white" alt="Live Workspace" /></a>
  <a href="https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/CONTRIBUTING.md"><img src="https://img.shields.io/badge/Frontend_Guide-amalda--frontend-24292F?style=for-the-badge&logo=github&logoColor=white" alt="Frontend Contributing Guide" /></a>
  <img src="https://img.shields.io/badge/Python-3.12+_Strict_Typing-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/Runtime-FastAPI_%2B_Render_Docker-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI Render Docker" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Document-CONTRIBUTING.md-111111?style=flat-square" alt="Document: CONTRIBUTING.md" />
  <img src="https://img.shields.io/badge/Memory_Ceiling-512_MB_Stateless_RAM-CC0000?style=flat-square" alt="512 MB RAM Ceiling" />
  <img src="https://img.shields.io/badge/Static_Scan-Bandit_0_High_%2F_0_Med-008800?style=flat-square" alt="Bandit 0 High / 0 Med" />
  <img src="https://img.shields.io/badge/Schema-Pydantic_v2_Strict-000000?style=flat-square" alt="Pydantic v2 Strict" />
  <img src="https://img.shields.io/badge/License-MIT-333333?style=flat-square" alt="License: MIT" />
</p>

</div>

---

We appreciate your interest in contributing to the **AMALDA Legal** backend engine (`amalda-backend`). Because this service ingests confidential commercial agreements and runs multi-agent legal adjudication, we enforce a strict engineering workflow to preserve **security, tenant isolation, zero-hallucination verification, and stateless 512 MB RAM reliability**.

> [!NOTE]
> **Contributing to the Frontend Workspace?**  
> For Next.js 16, React 19, Tailwind CSS v4, edge BFF proxies, and Cloudflare OpenNext contributions, please refer to the **[AMALDA Frontend Contributing Guide](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/CONTRIBUTING.md)**.

---

## Table of Contents

<details open>
<summary><b>Expand / Collapse Contribution Standards Index (9 Comprehensive Sections)</b></summary>

<br />

1. [Contribution Philosophy & Scope](#1-contribution-philosophy--scope)
2. [Forking, Branching & Commit Conventions](#2-forking-branching--commit-conventions)
   - [2.1 Fork & Branch Workflow](#21-fork--branch-workflow)
   - [2.2 Mandatory Branch Prefixes](#22-mandatory-branch-prefixes)
   - [2.3 Commit Message Standards](#23-commit-message-standards)
3. [Architectural Boundaries & Code Organization](#3-architectural-boundaries--code-organization)
4. [Python 3.12+ Strictness, Pydantic v2 & Static Code Quality](#4-python-312-strictness-pydantic-v2--static-code-quality)
   - [4.1 Strict Typing & Schema Validation](#41-strict-typing--schema-validation)
   - [4.2 Database Migrations & RLS Parity](#42-database-migrations--rls-parity)
5. [Security, Tenant Isolation, RLS & OWASP LLM Mandate](#5-security-tenant-isolation-rls--owasp-llm-mandate)
6. [Performance, 512 MB RAM Discipline & Zero-Hallucination Threshold](#6-performance-512-mb-ram-discipline--zero-hallucination-threshold)
7. [Mandatory Local, Security & Container Verification](#7-mandatory-local-security--container-verification)
8. [Pull Request Submission & Review Protocol](#8-pull-request-submission--review-protocol)
   - [8.1 Required Pull Request Information](#81-required-pull-request-information)
   - [8.2 Ready-to-Paste Pull Request Template](#82-ready-to-paste-pull-request-template)
9. [Governance, Licensing & Responsible Disclosure](#9-governance-licensing--responsible-disclosure)

</details>

---

<a id="1-contribution-philosophy--scope"></a>

## 1. Contribution Philosophy & Scope

Every contribution to `amalda-backend` is evaluated against four non-negotiable engineering pillars:

| Pillar | Operational Expectation |
| :--- | :--- |
| **Zero-Trust Security** | Zero hardcoded secrets, constant-time `X-API-Key` validation, strict Supabase JWT (`ES256`/`RS256`) + RLS tenant isolation, and active OWASP LLM prompt-injection defense. |
| **Strict Type & Schema Safety** | Mandatory Python 3.12+ type annotations across all async endpoints and services, paired with strict Pydantic v2 models enforcing length and range bounds. |
| **Zero-Hallucination Grounding** | Strict decoupling of generation (`clause_agent`, `risk_agent`, `judge_agent`) from bounded 2-pass NLI claim verification (`verifier_agent` $\rightarrow$ `trust_gate_node`). |
| **Stateless Cloud Resilience** | Non-blocking ASGI execution (`asyncio.to_thread`), zero local disk persistence, and lean memory discipline within Render's 512 MB Docker container budget. |

---

<a id="2-forking-branching--commit-conventions"></a>

## 2. Forking, Branching & Commit Conventions

<a id="21-fork--branch-workflow"></a>

### 2.1 Fork & Branch Workflow

All changes must be developed on a dedicated branch created from an up-to-date `main` branch. Never push directly to `main`.

```bash
# 1. Sync your local main branch
git checkout main
git pull origin main

# 2. Create a scoped feature or fix branch
git checkout -b feat/architecture-update
```

<a id="22-mandatory-branch-prefixes"></a>

### 2.2 Mandatory Branch Prefixes

Use clear, descriptive branch prefixes that immediately communicate the scope of the change:

| Prefix | Intended Scope | Example Branch Name |
| :--- | :--- | :--- |
| **`feat/`** | New API endpoints, document extractors, retrieval tuning, or agent capabilities | `feat/self-service-account-erasure` |
| **`fix/`** | Bug fixes, ASGI concurrency fixes, DB pool handling, or parser edge cases | `fix/ooxml-zip-bomb-guard` |
| **`security/`** | Auth hardening, CORS, rate limits, RLS migrations, or OWASP LLM guardrails | `security/jwt-issuer-enforcement` |
| **`perf/`** | Hybrid RRF latency improvements, memory reductions, or worker queue tuning | `perf/pgvector-batch-embeddings` |
| **`docs/`** | README, Proofs dossier, API docs, or governance documentation updates | `docs/update-contributing-guide` |
| **`chore/`** | Dependency pinning, Alembic migrations, Dockerfile, or CI workflow updates | `chore/pin-requirements-txt` |

<a id="23-commit-message-standards"></a>

### 2.3 Commit Message Standards

Follow **Conventional Commits** (`<type>(<scope>): <imperative summary>`) so automated changelogs and security audit trails remain clear:

```text
feat(account): add self-service GDPR/DPDP account deletion endpoint (DELETE /api/v1/account/me)
fix(workers): handle transient Supabase connection resets in db_queue
security(backend): disable production OpenAPI docs and enforce exact-origin CORS
perf(retrieval): tune Weighted Clean RRF stop-word filter for indemnity clauses
```

---

<a id="3-architectural-boundaries--code-organization"></a>

## 3. Architectural Boundaries & Code Organization

Maintain a strict separation of concerns across the backend module hierarchy. Coupling vector store adapters directly into LangGraph nodes or bypassing tenant security dependencies is grounds for immediate PR rejection.

| Directory / Layer | Execution Context | Permitted Responsibilities | Prohibited Patterns |
| :--- | :--- | :--- | :--- |
| **`main.py`** | ASGI Entrypoint | FastAPI lifespan, `RequestIDMiddleware`, security headers, strict CORS, SlowAPI handler, and `/health` probes. | Business logic, direct SQL queries, or enabling `/docs` in production. |
| **`app/api/v1/endpoints/`** | HTTP / SSE Routes | Request validation (Pydantic v2), auth/quota enforcement, `asyncio.to_thread` offloading, and sanitized responses. | Blocking synchronous I/O on the event loop or leaking raw tracebacks in HTTP `500`s. |
| **`app/core/`** | Security & Config | `security.py` (API key, JWKS JWT, root admin), `rate_limit.py`, `config.py`, and `supabase_client.py`. | Hardcoded fallback secrets or trusting client-spoofable `X-Forwarded-For[0]`. |
| **`app/agents/`** | LangGraph Core | 5-node `StateGraph` (`clause` $\rightarrow$ `risk` $\rightarrow$ `judge` $\rightarrow$ `verifier` $\rightarrow$ `trust_gate`) and 14-field `JudgeDecision`. | Direct database mutations or bypassing `verifier_agent` / `trust_gate_node`. |
| **`app/retrieval/`** | Hybrid Search | Supabase `pgvector` cosine search, `BM25Okapi` lexical reranking, and 80/20 Weighted Clean RRF fusion. | Queries missing `WHERE user_id = %s` tenant scoping. |
| **`app/parsers/`** | Ingestion & OCR | 9-format extraction registry, magic-byte MIME/ZIP validation, and 300 DPI Tesseract OCR fallback. | Unbounded file reads (`> 10 MB`), unguarded ZIP extraction (`> 50 MB`), or local disk persistence. |
| **`app/db/` & `alembic/`** | Persistence | SQLAlchemy ORM models, pooled PostgreSQL sessions, and Alembic schema migrations. | Raw unparameterized SQL string interpolation or tables missing Supabase RLS policies. |

---

<a id="4-python-312-strictness-pydantic-v2--static-code-quality"></a>

## 4. Python 3.12+ Strictness, Pydantic v2 & Static Code Quality

<a id="41-strict-typing--schema-validation"></a>

### 4.1 Strict Typing & Schema Validation

- **Python 3.12+ Type Hints:** Mandatory for all new async endpoints, helper functions, and service methods.
- **Pydantic v2 Input Bounds:** Every FastAPI route accepting JSON or query parameters must validate types, `min_length`, `max_length`, and allowed values server-side (e.g., `AnalysisQueryPayload` caps queries at `2,500` chars and `10` documents).
- **PEP 8 Compliance:** Keep functions modular, readable, and free of unused imports or dead fallback code.

<a id="42-database-migrations--rls-parity"></a>

### 4.2 Database Migrations & RLS Parity

- Any modification to `app/db/models.py` must include a clean Alembic migration (`alembic revision --autogenerate -m "<message>"`).
- Any newly introduced PostgreSQL table must include a corresponding **Supabase Row Level Security (RLS)** policy scoping access via `auth.uid()::text = user_id` and revoking `anon` privileges.

---

<a id="5-security-tenant-isolation-rls--owasp-llm-mandate"></a>

## 5. Security, Tenant Isolation, RLS & OWASP LLM Mandate

> [!CAUTION]
> **Zero-Tolerance Security Rule:** Pull Requests that introduce hardcoded secrets, weaken authentication/CORS, bypass `user_id` tenant scoping, or expose raw contract text without prompt-injection framing will be closed immediately.

All contributors must strictly uphold the following five security invariants:

1. **Zero Hardcoded Secrets & Constant-Time Checks:**
   - Never add default/fallback API keys or credentials in `app/core/security.py` or tests.
   - Always use `hmac.compare_digest` for API key and root admin email comparisons.
   - Never commit `.env` files, service role keys, or real client contracts to Git.

2. **Authentication & Tenant Isolation:**
   - Every `/api/v1/*` route must inherit `verify_api_key` and enforce `get_current_user` (or `require_root_admin` for `/api/v1/admin/*`).
   - Every SQL query, `pgvector` search, storage download, and cascade delete must strictly filter by `current_user["user_id"]`.

3. **Production Surface Lockdown:**
   - Keep `/docs`, `/redoc`, and `/openapi.json` disabled when `IS_PRODUCTION=True` (`ENVIRONMENT=production` or `RENDER=true`).
   - Keep `/health/deep` protected behind `X-API-Key` and never allow `allow_origins=["*"]` with `allow_credentials=True`.

4. **OWASP LLM Guardrails:**
   - Keep all retrieved document evidence wrapped inside `<untrusted_document_evidence>` delimiters with anti-override instructions.
   - Preserve per-account SlowAPI rate limits, PostgreSQL-backed daily AI quotas (`AMALDA_DAILY_AI_LIMIT`), and `asyncio.wait_for` execution timeouts.

5. **Safe Error Handling:**
   - Log full tracebacks server-side via `logger.error(..., exc_info=True)` and return only generic, sanitized messages to clients.

---

<a id="6-performance-512-mb-ram-discipline--zero-hallucination-threshold"></a>

## 6. Performance, 512 MB RAM Discipline & Zero-Hallucination Threshold

- **Non-Blocking Event Loop:** Offload all synchronous SQLAlchemy queries, `pgvector` searches, file parsing, and `agent_graph.invoke` / `.stream` calls via `asyncio.to_thread(...)`.
- **Stateless 512 MB RAM Budget:** Never load heavy local embedding models (keep embeddings on `gemini-embedding-001` via HTTP) and never buffer unbounded file uploads in memory.
- **Zero-Hallucination Threshold:** If your PR modifies `app/agents/` or the LangGraph reflection loop, you must include empirical proof that `verifier_agent` still audits `final_verdict` against source evidence, blocks ungrounded claims, and routes unresolved outputs through `trust_gate_node`.

---

<a id="7-mandatory-local-security--container-verification"></a>

## 7. Mandatory Local, Security & Container Verification

Before opening a Pull Request, every contributor must run and pass the complete verification pipeline locally:

```bash
# 1. Run unit & integration test suite
pytest

# 2. Run Bandit static security scan (must report 0 High and 0 Medium issues)
bandit -r app main.py

# 3. Verify local ASGI server startup & /health readiness
uvicorn main:app --host 0.0.0.0 --port 8000

# 4. Verify stateless Docker image build (if Dockerfile or requirements.txt changed)
docker build -t amalda-backend-verify .
```

> [!TIP]
> Set `ENVIRONMENT=development` in your local `.env` file to enable interactive Swagger docs at `http://localhost:8000/docs` during local testing.

---

<a id="8-pull-request-submission--review-protocol"></a>

## 8. Pull Request Submission & Review Protocol

<a id="81-required-pull-request-information"></a>

### 8.1 Required Pull Request Information

When opening a Pull Request against `main`, include the following four items in your PR description:

1. **Clear Summary of Architectural Changes:** What was modified and why.
2. **ASGI & Memory Impact:** Assessment of any impact on Uvicorn concurrency, Render's 512 MB RAM ceiling, or LLM latency.
3. **Environment Variable & Migration Updates:** Any new variables required in `.env.example` / Render Dashboard, Alembic migrations, or Supabase RLS SQL updates.
4. **Verification Evidence:** Confirmation of `pytest`, `bandit` (`0 High/Medium`), and CUAD v1 / Verifier proof (if touching retrieval or agents).

<a id="82-ready-to-paste-pull-request-template"></a>

### 8.2 Ready-to-Paste Pull Request Template

```markdown
## Summary of Changes
<!-- Describe the endpoint, retrieval, agent, or infrastructure changes and why they are needed. -->

## ASGI Concurrency & Memory Impact
<!-- Note any impacts on event-loop responsiveness, 512 MB Render RAM budget, or LLM failover latency. -->

## Environment Variables, Migrations & RLS Updates
- [ ] No environment variable, migration, or RLS changes required
- [ ] Requires updates (list below):
  - `VARIABLE_NAME`: Purpose
  - Alembic migration / Supabase RLS policy included

## Security & Architecture Checklist
- [ ] Python 3.12+ strict typing and Pydantic v2 input bounds applied
- [ ] Zero hardcoded secrets; `verify_api_key`, `get_current_user`, and `user_id` scoping preserved
- [ ] Production `/docs` lockdown, strict CORS, and `<untrusted_document_evidence>` framing intact
- [ ] Clean separation maintained between `parsers/`, `retrieval/`, `agents/`, and `endpoints/`
- [ ] (If modifying `app/agents/`) Proof attached that `verifier_agent` still blocks ungrounded claims

## Verification Confirmation
- [ ] `pytest` passes with zero errors
- [ ] `bandit -r app main.py` passes with 0 High and 0 Medium issues
- [ ] `uvicorn main:app` starts cleanly and `/health` returns `200 OK`
```

---

<a id="9-governance-licensing--responsible-disclosure"></a>

## 9. Governance, Licensing & Responsible Disclosure

- **License Alignment:** By submitting a Pull Request, you agree that your contributions will be licensed under the repository's **MIT License** (aligned with `amalda-frontend`).
- **Security Vulnerabilities:** Do not open public GitHub Issues for suspected security vulnerabilities, secret exposure, or authentication bypasses. Report security concerns privately via [`SECURITY.md`](./SECURITY.md) or directly to the principal maintainer at `osmanahkhan@gmail.com`.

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