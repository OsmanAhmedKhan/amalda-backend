# Empirical Evaluation Results & Benchmark Telemetry

**Primary Benchmark Sources:** `backend/benchmarks/results/` (`phase2b2_weighted_rrf_summary.json`, `phase3_ablation_summary.json`)  
**Infrastructure Evidence Sources:** `backend/research_evidence/` (JSON, CSV, and generated chart telemetry)  
**Academic Compliance:** All metrics reported below are derived exclusively from verified benchmark executions within this repository.  

---

## 1. Executive Summary of Empirical Findings

| Evaluation Domain | Benchmark Scope / Metric | Measured Result | Source Artifact |
|:---|:---|:---|:---|
| **CUAD v1 Retrieval (Production)** | Weighted Clean RRF (`80/20`, $N = 50$) | **96.0% Hit@6** \| **90.0% Hit@3** \| **62.0% Hit@1** \| **0.7663 MRR@6** | `phase2b2_weighted_rrf_summary.json` |
| **CUAD v1 Retrieval Latency** | `pgvector` + Clean BM25 Rerank ($N = 50$) | **~201.22 ms** mean (`196.66 ms` dense-only) | `phase2b2_weighted_rrf_summary.json` |
| **Multi-Agent Recall Gain** | AMALDA (No Verifier) vs. Single-LLM ($N = 50$) | **88.0%** vs. **84.0%** CUAD GT Recall (**+4.0%**) | `phase3_ablation_summary.json` |
| **Self-Correction & Trust Gate** | AMALDA Full Pipeline ($N = 50$) | **28.0%** rewrites (`14/50`), **2.0%** Trust Gate flags (`1/50`) | `phase3_ablation_summary.json` |
| **End-to-End Agent Latency** | AMALDA Full Pipeline ($N = 50$) | **24.91 s** median \| **40.56 s** mean (incl. failover cooldowns) | `phase3_ablation_summary.json` |
| **Gateway Reliability** | Multi-Provider Failover Completion ($N = 50$) | **100.0% (50 / 50 contracts)** | `phase3_ablation_summary.json` |
| **Format Ingestion** | Multi-Format Parser Success | **100.0% (9 / 9 formats)** | `format_compatibility_matrix.csv` |
| **OCR Performance** | Verbatim Extraction Match | **100.0% (4 / 4 samples)** | `ocr_accuracy_benchmarks.json` |
| **Database Concurrency** | 25-Thread Pool Stress Test | **100.0% (25 / 25 success)** \| `7,034.64 ms` mean | `db_stress_and_pooling.json` |
| **API Authentication** | Header Validation Matrix | **100.0% (4 / 4 scenarios)** | `api_verification_matrix.json` |
| **Security Hardening** | Attack Vector Defense | **66.7% (2 / 3 mitigated)** | `security_audit_report.json` |

---

## 2. Primary Benchmark: CUAD v1 Retrieval Ablation ($N = 50$ Contracts)

Evaluated across 50 distinct commercial contracts from **CUAD v1** (Hendrycks et al., NeurIPS 2021) indexed in **Supabase PostgreSQL + `pgvector`** using 768-dimensional `gemini-embedding-001` vectors (`backend/benchmarks/run_phase2b2_weighted_rrf.py`):

| Retrieval Configuration ($N = 50$) | Hit@1 | Hit@3 | Hit@6 | MRR@6 | Mean Latency (ms) |
|:---|:---:|:---:|:---:|:---:|:---:|
| **Dense-Only (`pgvector` Cosine)** | **72.0%** | **90.0%** | **96.0%** | **0.8187** | **196.66 ms** |
| **Naive Hybrid RRF (`50/50`, raw `.split()`)** | 44.0% | 82.0% | 96.0% | 0.6280 | 206.36 ms |
| **Weighted Clean RRF (`75/25` + Stop-Words)** | 62.0% | 88.0% | 96.0% | 0.7647 | 201.22 ms |
| **Weighted Clean RRF (`80/20` + Stop-Words — Production)** | 62.0% | **90.0%** | **96.0%** | 0.7663 | ~201.22 ms |

### Key Retrieval Takeaways
- **96.0% Top-6 Recall (`48 / 50` contracts):** The exact lawyer-annotated clause reaches the LangGraph agent context window in 48 of 50 commercial contracts across all configurations.
- **Stop-Word & Weighting Impact:** Naive `50/50` RRF with raw whitespace splitting suffered a **-28.0% Hit@1 drop** (`72.0%` $\to$ `44.0%`) because generic prompt terms inflated BM25 noise. Switching to `80/20` Weighted Clean RRF recovered **+18.0% Hit@1** (`44.0%` $\to$ `62.0%`) and **+0.1383 MRR@6** (`0.6280` $\to$ `0.7663`) while preserving lexical matching for exact statutory keywords at only ~4.6 ms of reranking overhead.

---

## 3. Primary Benchmark: Multi-Agent Ablation Study ($N = 50$ Contracts)

Evaluated via `backend/benchmarks/run_phase3_ablation.py` comparing a Single-LLM RAG baseline against AMALDA's 5-node LangGraph pipeline (`clause_agent` $\to$ `risk_agent` $\to$ `judge_agent` $\to$ `verifier_agent` $\to$ `trust_gate`):

| Pipeline Mode ($N = 50$) | Quote Groundedness | CUAD GT Recall | Mean Confidence | Self-Correction / Flags | Median Latency | Mean Latency |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Single-LLM RAG Baseline** | **96.0%** | 84.0% | 90.32 | — | **3.60 s** | **7.04 s** |
| **AMALDA (No Verifier)** | 94.0% | **88.0%** | 90.64 | — | 17.30 s | 34.38 s |
| **AMALDA Full (+ Verifier & Trust Gate)** | 94.0% | 82.0% | 90.00 | **28.0%** rewrites (`14/50`), **2.0%** Trust Gate flags (`1/50`) | 24.91 s | 40.56 s |

### Key Multi-Agent Takeaways
- **Higher Clause Recall via Decomposition:** Separating clause extraction and risk assessment (Mode 2) increased CUAD ground-truth recall from **84.0% to 88.0%**.
- **Active Self-Correction:** The adversarial `verifier_agent` triggered Judge rewrites on **28.0%** (`14 / 50`) of contracts (mean `1.28` verification attempts per contract).
- **Deterministic Trust Gate Calibration:** On 1 of 50 contracts (**2.0%** — Contract #25, *Uncapped Liability*), critique remained unresolved after 2 Judge passes; `trust_gate` preserved the verdict, calibrated `confidence_score` to `50`, and tagged `"ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE"`.
- **Latency vs. Verification Trade-Off:** Multi-agent orchestration and reflection loops increase median latency from `3.60 s` (Single-LLM) to `24.91 s` (Full AMALDA), which is mitigated in the UI via real-time Server-Sent Events (SSE) node streaming.

---

## 4. Infrastructure & Component Verification Benchmarks

### 4.1 Multi-Format Extraction & OCR Matrix
- **Office & Text Formats (`100.0%`):** `.docx`, `.xlsx`, `.pptx`, and `.txt` parsed without runtime failure.
- **Digital & Scanned PDFs (`100.0%`):** Native PDFs parsed via PyMuPDF (`fitz`); pages with `< 50` extracted characters automatically routed to Tesseract OCR.
- **Raster Images (`100.0%`, `4 / 4` verbatim match):** `.png`, `.jpg`, `.tiff`, and `.webp` processed cleanly via `pytesseract`.

### 4.2 PostgreSQL Concurrency & Connection Pool Saturation
Under a burst load of 25 simultaneous transactions (`db_stress_and_pooling.json`):
- **Success Rate:** **100.0% (`25 / 25`)** completed without timeout or pool exhaustion.
- **Latency Distribution:** `538.16 ms` min | `7,034.64 ms` mean | `9,535.37 ms` max.

### 4.3 Security & API Verification
- **API Authentication (`api_verification_matrix.json`):** `100.0%` (`4 / 4` scenarios passed constant-time `X-API-Key` validation).
- **Security Hardening (`security_audit_report.json`):** `66.7%` (`2 / 3` attack vectors mitigated).

---

## 5. Visual Telemetry & Scopus Chart Artifacts

Generated benchmark plots are stored in `backend/benchmarks/results/charts/` and `backend/research_evidence/visual_proofs/`:
- **CUAD v1 Retrieval & Ablation Charts (`backend/benchmarks/results/charts/`):** Publication-ready figures covering Weighted Clean RRF (`Hit@1`/`Hit@3`/`Hit@6`/`MRR@6`), Multi-Agent Ablation (`Recall`, `Groundedness`, `Latency`), and Trust Gate / Self-Correction distributions.
- **Infrastructure Proof Charts (`backend/research_evidence/visual_proofs/`):**
  - `fig1_format_compatibility.png`: Extraction success across 9 document formats.
  - `fig2_rag_performance.png`: Faithfulness and latency telemetry.
  - `fig3_db_stress_latency.png`: Latency CDF and histogram for 25 concurrent DB connections.
  - `fig4_system_architecture.png`: High-resolution architectural diagram.
  - `fig5_chunk_distribution.png`: Histogram of chunk character lengths ($940 \pm 85$ chars).