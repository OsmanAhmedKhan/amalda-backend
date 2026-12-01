# Frontend Architecture & Client State Management

* **Source Reference:** `amalda-frontend/src/`
* **Technologies:** Next.js 16 (App Router), React 19, TypeScript, TailwindCSS v4, TanStack Query, `react-pdf`, Supabase Auth
* **Deployment Target:** Cloudflare Pages

---

## 1. Application Layout & Route Architecture

The frontend uses Next.js App Router conventions with protected workspace route groups and server-side Backend-for-Frontend (BFF) proxies:

```text
amalda-frontend/src/app/
├── (auth)/
│   ├── login/page.tsx               # Supabase authentication (email/password, OAuth)
│   └── register/page.tsx            # Account registration
├── (workspace)/                     # Protected workspace layout (Sidebar + Header)
│   ├── layout.tsx                   # Auth gate guard + persistent sidebar
│   ├── dashboard/page.tsx           # Recent contracts, metrics, and risk overview
│   ├── documents/page.tsx           # Paginated document library with status polling
│   ├── upload/page.tsx              # Drag-and-drop multi-format upload zone
│   ├── analyze/page.tsx             # Split-pane legal analysis & in-browser PDF viewer
│   ├── settings/page.tsx            # User profile and workspace settings
│   └── api/                         # Server-side BFF proxy route handlers
│       ├── analyze/stream/route.ts  # SSE streaming proxy bridging to FastAPI
│       └── documents/file/route.ts  # Authenticated binary stream proxy
├── actions/
│   └── engine-actions.ts            # Next.js Server Actions for CRUD & status polling
└── proxy.ts                         # Middleware auth guard verifying Supabase JWT
```

---

## 2. In-Browser PDF Rendering (`CustomDocumentViewer.tsx`)

The analysis workspace embeds a custom PDF viewer built on `react-pdf`:

* **Authenticated Blob Loading:** Raw document bytes are streamed from Supabase Private Storage through the FastAPI backend (`/api/v1/documents/{filename}/download`) via server-side proxy routes and rendered as local object blob URLs.
* **Navigation & Zoom:** Supports zoom controls (`50%`–`200%`), page navigation, and native text selection.
* **Side-by-Side Verification:** Displays the source contract alongside the multi-agent SSE stream, risk scorecard, and `original_text` citations so users can verify extracted clauses directly against the document.

---

## 3. Asynchronous State Synchronization & Security

* **Server-State Caching (`@tanstack/react-query`):** Manages document lists, thread history, and background cache invalidation.
* **Ingestion Polling:** While a document is in `pending` or `processing` state, React Query polls `/api/v1/documents/{filename}/status` every `3.5` seconds until it reaches `completed` or `failed`.
* **Real-Time SSE Consumption:** `/api/analyze/stream` forwards FastAPI Server-Sent Events (`status` updates per LangGraph node and the final 14-field `JudgeDecision` `complete` payload) to the client UI.
* **Credential Isolation:** `BACKEND_API_KEY` and Supabase server-side credentials remain strictly in server environment variables (Server Actions / Route Handlers) and are never bundled into client-side JavaScript.