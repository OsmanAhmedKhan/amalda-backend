# User Interface & Screen Workflow Documentation

* **Platform:** AMALDA Web Application (Deployed on Cloudflare Pages Edge)
* **Technology Stack:** Next.js 16 (App Router), React 19, TailwindCSS v4, TanStack Query, Lucide React, `react-pdf`, Supabase Auth (`@supabase/ssr`)
* **Source Reference:** `amalda-frontend/src/app/(workspace)/`, `amalda-frontend/src/components/`, `amalda-frontend/src/proxy.ts`

---

## 1. Application Layout & Navigation Flow

The user journey is structured around a persistent modern sidebar layout protected by Supabase Auth JWT session verification (`proxy.ts`), ensuring all workspace views and API calls are strictly scoped to the authenticated tenant (`user_id`):

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        TOP APPLICATION HEADER                          │
│  [Workspace Breadcrumbs]       [API Status: Online]    [User Profile]  │
├─────────────┬──────────────────────────────────────────────────────────┤
│ SIDEBAR     │                   MAIN WORKSPACE AREA                    │
│             │                                                          │
│ Dashboard   │  - Dashboard: Tenant Metrics, Activity Feed, Risk Radar  │
│ Documents   │  - Documents: Data Grid, Status Polling, Storage Viewer  │
│ Upload      │  - Upload: 9-Format Dropzone, Validation, Progress Bar   │
│ Analysis    │  - Analysis: Side-by-Side In-Browser PDF & 5-Node SSE    │
│ Settings    │  - Settings: Supabase Session, LLM Gateway Failover      │
└─────────────┴──────────────────────────────────────────────────────────┘
```

---

## 2. Detailed Screen Specifications

### Screen 1: Dashboard (`/dashboard`)

* **Tenant-Scoped Metrics Tiles:**
  * Total Contracts Analyzed (`user_id` scoped)
  * High/Critical Risk Exposures Flagged
  * Median Pipeline Turnaround Time (**24.91 s** on $N = 50$ CUAD v1; masked interactively via live SSE streaming)
  * Overall Portfolio Compliance & Trust Gate Certification Rate (**98.0%** certified pass / **2.0%** warning flags)
* **Recent Analysis Feed:** Quick navigation to recently audited agreements stored in `query_audits` with color-coded risk badges (`LOW` green, `MEDIUM` yellow, `HIGH` orange, `CRITICAL` red).

### Screen 2: Document Management (`/documents`)

* **Table Columns:** Document Name, Size, MIME Type, Processing Status (`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`), Upload Date, Actions.
* **Real-Time Polling:** **TanStack Query** actively polls the tenant-scoped status endpoint every **3.5 s** for pending documents, auto-refreshing the row when background `db_queue.py` parsing, OCR, and `gemini-embedding-001` (`768-dim`) vectorization complete.
* **Actions:** Quick view in the authenticated PDF viewer, inspect document metadata, or trigger a **synchronized cascade purge** (atomically deleting `document_records` in Supabase PostgreSQL, the raw binary in Supabase Private Storage, and all tenant-scoped `document_chunks` vectors in `pgvector`).

### Screen 3: Multi-Format Upload Studio (`/upload`)

* **Interactive Drag-and-Drop Area:** Highlights on file hover and restricts uploads to all **9 verified legal formats** (`.pdf`, `.docx`, `.xlsx`, `.pptx`, `.txt`, `.png`, `.jpg`, `.tiff`, `.webp` — `100.0%` parser compatibility).
* **Client & Server Validation:** Prevents empty/unparseable files client-side; backend enforces magic-byte MIME verification, SHA-256 deduplication, and `SlowAPI` rate limiting (`10 req/min`).
* **Upload Progress Tracker:** Displays real-time upload progress to Supabase Private Storage followed by asynchronous background ingestion and immediate redirection to the workspace.

### Screen 4: Split-Pane Legal Analysis Workspace (`/analyze`)

The flagship analytical environment designed for human-in-the-loop legal verification:

* **Left Pane (In-Browser PDF Viewer — `CustomDocumentViewer.tsx`):**
  * Powered by `react-pdf` (`pdfjs-dist` worker thread) with `50%`–`200%` zoom controls, fit-to-width, page selector, and selectable text layers.
  * Streams raw contract binaries directly from **Supabase Private Object Storage** through the authenticated Next.js BFF proxy (`/api/documents/file`) into an in-memory Blob URL—zero public storage exposure.
* **Right Pane (Multi-Agent Interaction & Adjudication):**
  * **Query Input Bar & Dual-Tier Memory:** Legal practitioners submit targeted queries or conversational follow-ups backed by sliding thread memory (`history[-6:]`) and an `is_deep_dive` fast-path.
  * **Live Agent Reasoning Stepper:** Real-time SSE progress indicator (`POST /api/analyze/stream`) animating through all 5 LangGraph nodes:
    1. *Clause Extraction Agent* (`clause_agent`)
    2. *Risk Assessment Agent* (`risk_agent`)
    3. *Adjudication Judge Agent* (`judge_agent` — 14-field `JudgeDecision`)
    4. *Adversarial NLI Verification Agent* (`verifier_agent` — bounded 2-pass reflection loop)
    5. *Trust Gate Calibration* (`trust_gate_node`)
  * **Executive Verdict & Calibration Card:** Renders `final_verdict`, risk level badge, `risk_percentage` gauge, and calibrated `confidence_score` (`0`–`100`). If an assertion remains unresolved after 2 verification passes, the UI surfaces an explicit warning badge (`confidence_score = 50`, `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE`).
  * **Clause Provenance Drawer:** Displays the exact verbatim quote (`original_text`) alongside source document and page number for side-by-side verification in the left pane (`94.0%` quote groundedness on $N = 50$ CUAD v1).
  * **XAI Remediation & Strategic Action Plan:** Presents `xai_analysis`, `safe_alternative` redline wording, and `strategic_action_plan` negotiation guidance.

### Screen 5: Settings & System Audit (`/settings`)

* **Enterprise LLM Gateway Status:** Visual health indicators for the 4-provider failover pool (**Groq**, **Google Gemini**, **OpenRouter**, and **Cloudflare Workers AI** — `100.0%` completion across $N = 50$ CUAD v1).
* **Account & Session Management:** Manage active **Supabase Auth** JWT sessions and inspect BFF connectivity status.