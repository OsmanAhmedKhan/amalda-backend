<div align="center">

<img src="https://amaldalegal.pages.dev/icon.svg" alt="AMALDA Legal" width="72" height="72" />

# Security & Disclosure Policy

### AMALDA Backend Engine (`amalda-backend`)

*Adaptive Multi-Agent Legal Document Analysis — Stateless FastAPI, Hybrid RRF & LangGraph Core*

<p align="center">
  <a href="https://amalda-backend.onrender.com/health"><img src="https://img.shields.io/badge/Backend_Service-amalda--backend.onrender.com-000000?style=for-the-badge&logo=fastapi&logoColor=white" alt="Backend Service" /></a>
  <a href="https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/SECURITY.md"><img src="https://img.shields.io/badge/Frontend_Security_Policy-amalda--frontend-CC0000?style=for-the-badge&logo=github&logoColor=white" alt="Frontend Security Policy" /></a>
  <a href="mailto:osmanahkhan@gmail.com"><img src="https://img.shields.io/badge/Private_Security_Contact-osmanahkhan%40gmail.com-111111?style=for-the-badge&logo=gmail&logoColor=white" alt="Private Security Contact" /></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Document-SECURITY.md-111111?style=flat-square" alt="Document: SECURITY.md" />
  <img src="https://img.shields.io/badge/Supported_Branch-2.0.x_(main)-008800?style=flat-square" alt="Supported: 2.0.x (main)" />
  <img src="https://img.shields.io/badge/Acknowledgment_SLA-%E2%89%A4_48_Hours-2563EB?style=flat-square" alt="Acknowledgment SLA: 48 Hours" />
  <img src="https://img.shields.io/badge/Disclosure_Model-Coordinated_Private_Disclosure-000000?style=flat-square" alt="Coordinated Private Disclosure" />
  <img src="https://img.shields.io/badge/Runtime-FastAPI_%2B_Render_Docker-009688?style=flat-square" alt="FastAPI + Render Docker" />
</p>

<p align="center">
  <a href="#2-supported-versions--maintenance-lifecycle">Supported Versions</a> &nbsp;·&nbsp;
  <a href="#3-security-scope--threat-surface-taxonomy">Security Scope</a> &nbsp;·&nbsp;
  <a href="#5-cryptographic-secret-isolation--route-protection-controls">Zero-Trust Controls</a> &nbsp;·&nbsp;
  <a href="#6-api-gateway--rls-hardening-matrix">Gateway & RLS</a> &nbsp;·&nbsp;
  <a href="#8-reporting-a-vulnerability">Report Privately</a> &nbsp;·&nbsp;
  <a href="#10-response-triage--coordinated-disclosure-process">Response SLA</a> &nbsp;·&nbsp;
  <a href="#11-incident-containment--credential-rotation-runbook">Incident Runbook</a>
</p>

</div>

---

> [!CAUTION]
> **CRITICAL — ZERO PUBLIC VULNERABILITY DISCLOSURE:**  
> **Do NOT report security vulnerabilities through public GitHub Issues, public Pull Requests, Discussions, or commit comments.** Publicly disclosing flaws affecting constant-time API key auth, Supabase JWT verification, multi-tenant `pgvector` / RLS isolation, LLM prompt-injection defenses, or GDPR/DPDP account erasure puts active users and confidential legal documents at immediate risk. Use the private reporting channels specified in **[Section 8: Reporting a Vulnerability](#8-reporting-a-vulnerability)**.

> [!NOTE]
> **Companion Frontend Workspace Security Policy:**  
> This policy governs the **AMALDA Backend Engine** (`amalda-backend`, [`https://amalda-backend.onrender.com`](https://amalda-backend.onrender.com)), covering FastAPI ASGI ingress, `X-API-Key` validation, Supabase JWKS JWT verification, 9-format document extraction & OCR, Supabase PostgreSQL RLS & `pgvector` scoping, 5-node LangGraph & prompt-injection framing, `EnterpriseLLMGateway`, and account erasure. For vulnerabilities affecting the Next.js 16 workspace, `proxy.ts` middleware, BFF proxies, or client rendering, refer to the **[AMALDA Frontend Security Policy](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/SECURITY.md)**.

---

## Document Control & Security Governance Metadata

| Attribute | Specification |
| :--- | :--- |
| **Document Identifier** | `AMALDA-BE-SECURITY-DISCLOSURE-POLICY` |
| **Covered System** | **AMALDA Backend Engine** (`amalda-backend`, Python `3.12+` / FastAPI `0.141.1` / LangGraph / Supabase `pgvector`) |
| **Production Service** | [`https://amalda-backend.onrender.com`](https://amalda-backend.onrender.com) · Health: [`/health`](https://amalda-backend.onrender.com/health) |
| **Companion Frontend Policy** | [`amalda-frontend/SECURITY.md`](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/SECURITY.md) |
| **Active Supported Release** | `2.0.x` (`main` branch) |
| **Primary Security Custodian** | **Osman Ahmed Khan** (Principal Systems Architect & Engineering Lead) |
| **Private Disclosure Channels** | Direct Email: `osmanahkhan@gmail.com` · Private Message: [LinkedIn](https://www.linkedin.com/in/osman-ahmedkhan) |
| **Initial Acknowledgment SLA** | Within **48 hours** of private receipt |
| **Coordinated Disclosure Model** | Private verification  Remediation & Render/Supabase rollout Coordinated public credit |

---

## Table of Contents

<details open>
<summary><b>Expand / Collapse Complete Security & Disclosure Policy (13 Sections)</b></summary>

<br />

1. [Security Philosophy & Architectural Trust Boundaries](#1-security-philosophy--architectural-trust-boundaries)
2. [Supported Versions & Maintenance Lifecycle](#2-supported-versions--maintenance-lifecycle)
3. [Security Scope & Threat Surface Taxonomy](#3-security-scope--threat-surface-taxonomy)
4. [Out-of-Scope Boundaries & Cross-Repository Routing](#4-out-of-scope-boundaries--cross-repository-routing)
5. [Cryptographic, Secret Isolation & Route Protection Controls](#5-cryptographic-secret-isolation--route-protection-controls)
6. [API Gateway & RLS Hardening Matrix](#6-api-gateway--rls-hardening-matrix)
7. [LLM Orchestration, Ingestion & Cascade Deletion Controls](#7-llm-orchestration-ingestion--cascade-deletion-controls)
8. [Reporting a Vulnerability](#8-reporting-a-vulnerability)
9. [Severity Classification & Impact Triage Matrix](#9-severity-classification--impact-triage-matrix)
10. [Response, Triage & Coordinated Disclosure Process](#10-response-triage--coordinated-disclosure-process)
11. [Incident Containment & Credential Rotation Runbook](#11-incident-containment--credential-rotation-runbook)
12. [Safe Harbor & Good-Faith Research Guidelines](#12-safe-harbor--good-faith-research-guidelines)
13. [Pre-Merge Security Verification Checklist & Companion Policies](#13-pre-merge-security-verification-checklist--companion-policies)

</details>

---

<a id="1-security-philosophy--architectural-trust-boundaries"></a>

## 1. Security Philosophy & Architectural Trust Boundaries

Security, multi-tenant isolation, and data integrity are fundamental to the **AMALDA Backend Engine** (`https://amalda-backend.onrender.com`). Because the service processes confidential commercial agreements across stateless containers and external LLM/embedding providers, `amalda-backend` enforces **Zero-Trust Ingress, Tenant Scoping, and Prompt-Injection Framing**:

- **Every Caller Is Verified:** All `/api/v1/*` routes enforce constant-time `X-API-Key` validation (`hmac.compare_digest`), tenant routes require verified Supabase JWKS JWTs (`ES256`/`RS256` with `exp`, `sub`, audience, and issuer checks), and `/api/v1/admin/*` routes enforce `ROOT_ADMIN_EMAIL`.
- **Untrusted Evidence Separation:** Uploaded binaries undergo magic-byte MIME and OOXML ZIP-bomb validation; retrieved contract excerpts are wrapped inside `<untrusted_document_evidence>` delimiters so hidden instructions inside contracts cannot override system directives.
- **Database & Storage Defense-in-Depth:** Every application table in Supabase PostgreSQL enforces Row Level Security (`auth.uid()`) with `anon` privileges revoked, paired with explicit `WHERE user_id = %s` scoping across SQL, `pgvector`, and Private Object Storage.

### Trust Zone & Security Boundary Architecture

```mermaid
flowchart TB
    subgraph Zone0["Zone 0 — Untrusted External Callers & BFF Layer"]
        FE["amalda-frontend (Cloudflare Workers)<br/>Supabase SSR Auth · X-API-Key + Bearer JWT"]
        DirectClient["Direct API Callers / Probes<br/>/health (Public) · /health/deep (X-API-Key)"]
    end

    subgraph Zone1["Zone 1 — Stateless FastAPI Gateway (Render Docker)"]
        MW["RequestIDMiddleware & CORS<br/>Exact Allowlist · nosniff · X-Frame-Options"]
        AuthGate["Security Gate (app/core/security.py)<br/>hmac.compare_digest · PyJWKClient · require_root_admin"]
        Limiter["SlowAPI Rate Limiter & Quotas<br/>JWT sub / CF-Connecting-IP · 24h DB AI Quota"]
        Endpoints["v1 Endpoints<br/>documents · analysis · account · admin"]
    end

    subgraph Zone2["Zone 2 — Protected Data & Inference Backplanes"]
        PG["Supabase PostgreSQL + RLS + pgvector<br/>80/20 Weighted Clean RRF"]
        Storage["Supabase Private Storage<br/>Encrypted Binaries & Cascade Purge"]
        Gateway["EnterpriseLLMGateway<br/>Groq · Gemini · OpenRouter · CF AI"]
    end

    FE -->|"HTTPS + X-API-Key + JWT"| MW
    DirectClient --> MW
    MW --> AuthGate
    AuthGate --> Limiter
    Limiter --> Endpoints
    Endpoints --> PG
    Endpoints --> Storage
    Endpoints --> Gateway
```

---

<a id="2-supported-versions--maintenance-lifecycle"></a>

## 2. Supported Versions & Maintenance Lifecycle

Security patches, dependency remediations, and RLS/ASGI hardening updates are actively maintained on the **`2.0.x`** release line tracking `main`:

| Version | Status | Security Updates | Maintenance Policy |
| :--- | :---: | :---: | :--- |
| **`2.0.x` (`main`)** | Active | ✅ | Receives immediate security hotfixes, JWT/RLS hardening, gateway guardrails, and dependency updates |
| **`1.0.x`** | Legacy | ❌ | Unsupported prior generation; deployments must run `2.0.x` (`main`) |
| **`< 1.0`** | Deprecated | ❌ | End-of-life; no security patches or backports |

---

<a id="3-security-scope--threat-surface-taxonomy"></a>

## 3. Security Scope & Threat Surface Taxonomy

We prioritize prompt mitigation of vulnerabilities affecting the six primary backend security boundaries:

### 3.1 Authentication, Authorization & Production Surface

- Constant-time `X-API-Key` validation (`verify_api_key`), zero-fallback production secret checks, and Supabase JWKS JWT verification (`get_current_user`).
- Privilege escalation or bypass of `require_root_admin` on `/api/v1/admin/*` or `/health/deep`.
- Accidental exposure of `/docs`, `/redoc`, or `/openapi.json` when `IS_PRODUCTION=True`.

### 3.2 Multi-Tenant Isolation & Supabase RLS

- Cross-tenant data access (IDOR) across `document_records`, `conversation_threads`, `chat_messages`, `query_audits`, `document_memories`, or `document_chunks`.
- Missing or overly permissive Supabase RLS policies, `anon` role grants, or bypasses in synchronized cascade deletes (`DELETE /api/v1/documents/{filename}`, `DELETE /api/v1/account/me`, `/api/v1/admin/users/{user_id}`).

### 3.3 Document Extraction, OCR & Storage Ingress

- Magic-byte MIME spoofing, OOXML zip-bomb / decompression limits, path traversal in filenames, or unbounded memory allocation in `ExtractorRegistry` and Tesseract OCR.
- Unauthorized cross-tenant binary streaming via `/download` or `/chunks`.

### 3.4 LLM Prompt Injection, Quotas & Rate Limiting

- Indirect prompt injection escaping `<untrusted_document_evidence>` delimiters to exfiltrate system prompts, internal URLs, or cross-user context.
- Bypass of SlowAPI per-account (`sub`) / `CF-Connecting-IP` rate limits or PostgreSQL-backed daily AI quotas (`AMALDA_DAILY_AI_LIMIT`).

### 3.5 Transport, CORS & Error Handling

- Wildcard CORS (`*`) combined with credentials, header smuggling, or leakage of stack traces, SQL errors, or secrets in HTTP `500` / SSE error payloads.

### 3.6 Supply Chain & Worker Queue Integrity

- High/Critical vulnerabilities in Python dependencies (`pip-audit` / `bandit`), orphaned task sweeps, or race conditions in `db_queue.py`.

---

<a id="4-out-of-scope-boundaries--cross-repository-routing"></a>

## 4. Out-of-Scope Boundaries & Cross-Repository Routing

| Finding Category | Routing Destination | Rationale |
| :--- | :--- | :--- |
| **Next.js 16 SSR, `proxy.ts`, OAuth callback, BFF proxies, client PDF/redline XSS, Cloudflare Worker config** | [AMALDA Frontend Security Policy](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/SECURITY.md) | Owned and remediated inside `amalda-frontend` |
| **Platform flaws in Render, Supabase Cloud, Cloudflare Workers, or upstream LLM APIs** | Respective Vendor Security Programs | Managed by third-party infrastructure providers |
| **Informational / non-exploitable scanner noise or documented CUAD v1 / LLM variance** | Documented Boundaries | Tracked in [`README.md`](./README.md) and [`DISCLAIMER.md`](./DISCLAIMER.md) |

---

<a id="5-cryptographic-secret-isolation--route-protection-controls"></a>

## 5. Cryptographic, Secret Isolation & Route Protection Controls

| Classification | Variables | Required Security Invariant |
| :--- | :--- | :--- |
| **Required Secrets** | `API_KEY`, `DATABASE_URL`, `SUPABASE_SECRET_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY*`, `OPENROUTER_API_KEY`, `CLOUDFLARE_API_KEY` | Loaded from host environment only; zero hardcoded fallbacks in production; never logged or returned in API errors. |
| **Runtime & Auth Config** | `ENVIRONMENT`, `ALLOWED_ORIGINS`, `SUPABASE_URL`, `ROOT_ADMIN_EMAIL` | Enforces production mode, exact-origin CORS, JWT issuer validation, and root admin identity checks. |
| **Repository Hygiene** | `.env`, `.env.*`, `logs/` | Excluded via `.gitignore`; never committed to Git history. |

---

<a id="6-api-gateway--rls-hardening-matrix"></a>

## 6. API Gateway & RLS Hardening Matrix

| Control Layer | Enforcement Mechanism | Target Guarantee |
| :--- | :--- | :--- |
| **API Ingress Auth** | `hmac.compare_digest` on `X-API-Key` | Constant-time rejection of missing or forged keys |
| **User Identity** | `PyJWKClient` (`ES256`/`RS256`, `exp`, `sub`, `iss`, `aud`) | Rejects expired, unsigned, or wrong-issuer tokens |
| **Database RLS** | `auth.uid()::text = user_id` + `REVOKE ALL FROM anon` | Blocks unauthenticated PostgREST & cross-tenant access |
| **Rate & Quota Shaping** | SlowAPI (`sub` / `CF-Connecting-IP`) + 24h DB quota | Mitigates brute-force, scraping, and LLM credit drain |

---

<a id="7-llm-orchestration-ingestion--cascade-deletion-controls"></a>

## 7. LLM Orchestration, Ingestion & Cascade Deletion Controls

- **Prompt-Injection Framing:** Retrieved contract chunks are delimited with `<untrusted_document_evidence>` and paired with explicit anti-override instructions.
- **Bounded Execution:** `AnalysisQueryPayload` caps query length (`2,500` chars) and document counts (`10`), while `asyncio.wait_for` enforces `AMALDA_AI_TIMEOUT_SECONDS`.
- **Atomic Erasure:** `DELETE /api/v1/account/me` and admin hard-delete routes purge Supabase Storage objects, `pgvector` embeddings, SQL records, chat threads, preferences, and Supabase Auth accounts.

---

<a id="8-reporting-a-vulnerability"></a>

## 8. Reporting a Vulnerability

> [!CAUTION]
> **CRITICAL: Do not report security vulnerabilities through public GitHub issues.**

If you discover a vulnerability within the **AMALDA Backend Engine (`amalda-backend`)**, contact **Osman Ahmed Khan** privately:

- **Direct Email (Primary):** `osmanahkhan@gmail.com` *(Subject: `[SECURITY][amalda-backend] <Short Summary>`)*
- **Private Message:** [LinkedIn — Osman Ahmed Khan](https://www.linkedin.com/in/osman-ahmedkhan)

Please include:

1. A detailed technical description of the vulnerability and affected module/endpoint.
2. Minimal, redacted steps to reproduce the exploit.
3. Potential impact on the ASGI gateway, tenant isolation (`user_id`), Supabase RLS / `pgvector` store, LLM prompt-injection defenses, or account erasure.

---

<a id="9-severity-classification--impact-triage-matrix"></a>

## 9. Severity Classification & Impact Triage Matrix

| Severity | Priority | Representative `amalda-backend` Scenarios | Target Remediation Cadence |
| :--- | :---: | :--- | :--- |
| **Critical (`P0`)** | Immediate | Cross-tenant `user_id` / RLS bypass, `API_KEY` or `SUPABASE_SECRET_KEY` exposure, unauthenticated admin/erasure access | Immediate containment & hotfix |
| **High (`P1`)** | Urgent | JWT signature/issuer bypass, prompt-injection data exfiltration, OOXML/OCR RCE or DoS, unauthenticated `/health/deep` leak | Priority patch in `2.0.x` |
| **Medium (`P2`)** | Standard | Quota/rate-limit bypass, CORS misconfiguration, verbose error detail on non-sensitive routes | Scheduled `2.0.x` release |
| **Low (`P3`)** | Hardening | Defense-in-depth header tweaks, non-sensitive logging improvements | Routine hardening cycle |

---

<a id="10-response-triage--coordinated-disclosure-process"></a>

## 10. Response, Triage & Coordinated Disclosure Process

Reports are reviewed strictly, and you will receive an acknowledgment within **48 hours**. Cross-repository fixes are coordinated with [`amalda-frontend`](https://github.com/OsmanAhmedKhan/amalda-frontend).

---

<a id="11-incident-containment--credential-rotation-runbook"></a>

## 11. Incident Containment & Credential Rotation Runbook

1. **Revoke:** Immediately rotate compromised `API_KEY`, `SUPABASE_SECRET_KEY`, or LLM provider keys in their respective consoles.
2. **Sync Secrets:** Update `API_KEY` on Render and `AMALDA_BACKEND_API_KEY` on Cloudflare Workers in lockstep.
3. **Redeploy:** Trigger a clean redeploy on Render and Cloudflare so old worker isolates drop revoked credentials.
4. **Audit:** Inspect `AMALDA_API` logs, Supabase Auth logs, and `QueryAudit` records for unauthorized activity.
5. **Verify:** Confirm `/health` returns `200 OK`, `/docs` returns `404` in production, and tenant isolation passes two-account testing.

---

<a id="12-safe-harbor--good-faith-research-guidelines"></a>

## 12. Safe Harbor & Good-Faith Research Guidelines

- Conduct testing strictly against authorized test accounts or your own local/staging environment—never run destructive load floods, data deletion against real users, or third-party scanning.
- Do not access, exfiltrate, or modify other users' contracts or personal data.
- Good-faith researchers who follow this policy will not face retaliatory action from the maintainers.

---

<a id="13-pre-merge-security-verification-checklist--companion-policies"></a>

## 13. Pre-Merge Security Verification Checklist & Companion Policies

- [ ] `bandit -r app main.py` reports `0 High` and `0 Medium` issues.
- [ ] `pytest` passes with zero regressions.
- [ ] No hardcoded secrets, `.env` files, or `NEXT_PUBLIC_`-style leaks introduced.
- [ ] All SQL, `pgvector`, storage, and deletion paths enforce `user_id` and Supabase RLS parity.
- [ ] Companion docs synced: [`README.md`](./README.md), [`CONTRIBUTING.md`](./CONTRIBUTING.md), [`DISCLAIMER.md`](./DISCLAIMER.md), [`MAINTAINERS.md`](./MAINTAINERS.md), [`LICENSE`](./LICENSE), and [`amalda-frontend/SECURITY.md`](https://github.com/OsmanAhmedKhan/amalda-frontend/blob/main/SECURITY.md).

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