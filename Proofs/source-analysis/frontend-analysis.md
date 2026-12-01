# Frontend Implementation Source Code Analysis

* **Files Analyzed:**
  * `amalda-frontend/src/app/(workspace)/analyze/page.tsx`
  * `amalda-frontend/src/app/(workspace)/documents/page.tsx`
  * `amalda-frontend/src/app/actions/engine-actions.ts`
  * `amalda-frontend/src/components/CustomDocumentViewer.tsx`
  * `amalda-frontend/src/proxy.ts`
* **Runtime Target:** Next.js 16 (App Router) + React 19 + TailwindCSS v4 (Deployed on Cloudflare Pages Edge)

## 1. Supabase Auth & Backend-for-Frontend (BFF) Security Pattern

The frontend enforces a strict server-side security boundary so internal FastAPI credentials and tenant-scoping logic are never exposed to the browser bundle:

* **JWT Session Guard (`proxy.ts`):** Verifies **Supabase Auth** JWT session cookies on every protected `(workspace)` route and extracts the authenticated tenant `user_id`.
* **Server Actions & BFF Route Handlers (`engine-actions.ts`, `/api/analyze/stream`, `/api/documents/*`):**
  * Execute strictly on the server side, injecting the server-only `X-API-Key` header (`BACKEND_API_KEY`) and verified `user_id` into upstream requests to the Stateless Render FastAPI backend.
  * Relay Server-Sent Events (SSE) streams and binary document payloads cleanly to client React components.

## 2. Real-Time SSE Streaming & Ingestion Polling

* **Live 5-Node Reasoning Trace (`analyze/page.tsx`):** Consumes `POST /api/analyze/stream` via SSE to render real-time progress across `clause_agent` $\to$ `risk_agent` $\to$ `judge_agent` $\to$ `verifier_agent` $\to$ `trust_gate`, masking the `24.91 s` median end-to-end latency.
* **14-Field `JudgeDecision` Scorecard:** Renders the executive `final_verdict`, risk percentage gauge, calibrated Trust Gate `confidence_score` (`50` + warning badge on unresolved 2-pass flags), contract metadata chips, verbatim grounded quote (`original_text` + page citation), and XAI redline remediation (`safe_alternative`, `strategic_action_plan`).
* **Asynchronous Ingestion Polling (`documents/page.tsx`):** Uses **TanStack Query** (`3.5 s` polling interval) to track background `PENDING` $\to$ `COMPLETED` transitions as Render parses, OCRs, embeds (`768-dim`), and upserts documents into Supabase `pgvector`.

## 3. In-Browser Document Streaming (`CustomDocumentViewer.tsx`)

`CustomDocumentViewer.tsx` streams raw legal PDFs from **Supabase Private Object Storage** through the authenticated BFF proxy (`/api/documents/file`) and instantiates an in-memory Blob URL:

* Renders pages natively via `react-pdf` (`pdfjs-dist` worker thread) with `50%`–`200%` zoom controls and selectable text layers.
* Prevents direct public storage exposure by authenticating every binary fetch against the active tenant `user_id`.
* Enables side-by-side human-in-the-loop verification so legal practitioners can inspect verbatim AI quote citations directly alongside the source contract page.