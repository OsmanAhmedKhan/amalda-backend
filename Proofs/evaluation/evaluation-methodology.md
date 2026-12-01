# Evaluation Methodology & Benchmark Framework

* **Primary Benchmark Sources:** `backend/benchmarks/` (`run_phase2b2_weighted_rrf.py`, `run_phase3_ablation.py`)

* **Infrastructure Evidence Sources:** `backend/research_evidence/`

* **Purpose:** Formal scientific evaluation methodology for AMALDA's document ingestion, hybrid retrieval, multi-agent reasoning, database scalability, and security posture.

## 1. Multi-Dimensional Evaluation Strategy

The AMALDA evaluation framework measures five core engineering dimensions across both controlled infrastructure tests and an $N = 50$ commercial contract benchmark drawn from **CUAD v1** (Contract Understanding Atticus Dataset, Hendrycks et al., NeurIPS 2021 — 510 expert-annotated commercial contracts across 41 clause categories):

```
┌────────────────────────────────────────────────────────────────────────┐
│                      AMALDA EVALUATION SUITE                           │
├────────────────────┬────────────────────┬──────────────────────────────┤
│ 1. Extraction & OCR│ 2. Retrieval (N=50)│ 3. Multi-Agent Ablation(N=50)│
│  - 9-Format Matrix │  - Hit@1/3/6, MRR@6│  - Quote Groundedness        │
│  - Tesseract OCR   │  - Dense vs. RRF   │  - CUAD GT Recall & Latency  │
│                    │  - Query Latency   │  - Self-Correction & Gate    │
├────────────────────┼────────────────────┼──────────────────────────────┤
│ 4. Stress & Scaling│ 5. API & Tenancy   │                              │
│  - 25-Thread Pool  │  - X-API-Key Auth  │                              │
│  - Latency Profile │  - Traversal/MIME  │                              │
└────────────────────┴────────────────────┴──────────────────────────────┘

```

## 2. Methodology by Dimension

### Dimension 1: Document Format Extraction & OCR

* **Dataset:** 9 distinct legal document files covering `PDF`, `DOCX`, `XLSX`, `PPTX`, `TXT`, and raster image formats (`PNG`, `JPG`, `TIFF`, `WEBP`).

* **Test Metric:** Exception-free parsing, complete UTF-8 text extraction, and character density validation.

* **OCR Fallback Protocol:** Controlled degradation tests on scanned legal documents where native PyMuPDF (`fitz`) extraction yields $< 50$ characters/page, triggering Tesseract OCR fallback and measuring verbatim string match against ground-truth text.

### Dimension 2: Retrieval Ablation ($N = 50$ CUAD v1 Contracts)

* **Corpus:** 50 distinct commercial contracts from CUAD v1 indexed into Supabase PostgreSQL + `pgvector` using 768-dimensional `gemini-embedding-001` embeddings ($\approx 1,000$-character chunks, $\approx 200$-character overlap).

* **Configurations Evaluated:**

  1. **Dense-Only:** `pgvector` Cosine distance (`<=>`)

  2. **Naive Hybrid RRF:** `50/50` fusion weights with raw whitespace `.split()` tokenization

  3. **Weighted Clean RRF (75/25):** Regex + stop-word-filtered `BM25Okapi`

  4. **Weighted Clean RRF (80/20 — Production):** Regex + stop-word-filtered `BM25Okapi`

* **Metrics:**

  * **Top-**$K$ **Hit Rate (**$\text{Hit}@K$**)** for $K \in \{1, 3, 6\}$:
    

    $$
    \text{Hit}@K = \frac{1}{N}\sum_{i=1}^{N} \mathbb{I}(\text{Gold Clause} \in \text{Top-}K_i)
    $$

  * **Mean Reciprocal Rank (**$\text{MRR}@6$**)** (where $\frac{1}{\text{rank}_i} = 0$ if not found in Top-6):
    

    $$
    \text{MRR}@6 = \frac{1}{N}\sum_{i=1}^{N} \frac{1}{\text{rank}_i}
    $$

  * **Query Latency:** Mean end-to-end retrieval latency ($\text{ms}$).

### Dimension 3: Multi-Agent Ablation & Verification ($N = 50$ CUAD v1 Contracts)

* **Experimental Design (`run_phase3_ablation.py`):** Three-way controlled ablation over the same 50 CUAD v1 contracts and Top-6 retrieved evidence contexts:

  1. **Mode 1 — Single-LLM RAG Baseline:** Direct single-prompt extraction into the 14-field `JudgeDecision` schema.

  2. **Mode 2 — AMALDA (No Verifier):** `clause_agent` $\to$ `risk_agent` $\to$ `judge_agent`.

  3. **Mode 3 — AMALDA Full (+ Verifier & Trust Gate):** Full 5-node LangGraph workflow with bounded reflection (`verification_attempts < 2`) and deterministic `trust_gate` calibration (`confidence_score = 50` if critique remains unresolved after 2 Judge passes).

* **Metrics:**

  * **Quote Groundedness:** Fraction of contracts whose `original_text` quote is verified directly against the retrieved evidence context.

  * **CUAD Ground-Truth Recall:** Fraction of contracts where the verdict accurately captures the expert-annotated CUAD clause.

  * **Self-Correction & Trust Gate Rates:** Percentage of contracts triggering a Verifier-driven Judge rewrite and percentage flagged by `trust_gate`.

  * **Latency Profile:** Median and mean end-to-end execution time (seconds), including upstream `EnterpriseLLMGateway` provider failover cooldowns.

### Dimension 4: Database Connection Pool Stress

* **Configuration:** 25 concurrent transaction threads dispatched simultaneously against the Supabase PostgreSQL connection pool (`db_stress_and_pooling.json`).

* **Telemetry:** Transaction completion rate (`25 / 25` target) and latency distribution (`min`, `mean`, and `max` in milliseconds).

### Dimension 5: API Security & Multi-Tenant Isolation Audit

* **Authentication Matrix (`api_verification_matrix.json`):** Validates missing `X-API-Key`, malformed key, valid key, and constant-time comparison (`secrets.compare_digest`).

* **Attack Vectors (`security_audit_report.json`):** Evaluates SQL injection strings in query payloads, path traversal payloads (`../../etc/passwd`), MIME spoofing (executable renamed as `.pdf`), and tenant `user_id` scoping across `document_records` and `document_chunks`.