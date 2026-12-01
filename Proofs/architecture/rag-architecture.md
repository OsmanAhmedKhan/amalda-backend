# RAG Architecture: Multi-Tenant Ingestion, Cloud Embeddings & Weighted Clean RRF Retrieval

* **Source Reference:** `backend/app/retrieval/vector_store.py`, `backend/app/parsers/`, `backend/app/services/document_processor.py`, `backend/app/workers/db_queue.py`
* **Components:** PyMuPDF (`fitz`), Tesseract OCR, Gemini `gemini-embedding-001` (768-dim HTTP Batch), Supabase PostgreSQL + `pgvector`, `BM25Okapi`

---

## 1. Dual-Track Document Ingestion & Chunking

The ingestion pipeline handles both native digital documents and scanned image files through an automated dual-track workflow before persisting vectors per tenant (`user_id`):

```text
[Raw Document File]
        │
        ▼
[MIME Inspection & SHA-256 Deduplication]
        │
        ├──────────────────────┬──────────────────────┐
        ▼                      ▼                      ▼
  [PDF Documents]       [Office Docs]          [Raster Images]
  (PyMuPDF / fitz)    (DOCX, XLSX, PPTX)     (JPG, PNG, TIFF, WEBP)
        │                      │                      │
        ▼                      │                      ▼
[Text Density Check]           │                [Tesseract OCR]
(< 50 chars / page?)           │                      │
  ├── Yes ➔ [Tesseract OCR]    │                      │
  └── No  ➔ [Native Text Stream]                      │
        │                      │                      │
        └──────────────────────┼──────────────────────┘
                               ▼
                    [Sliding Window Chunking]
                  (~1,000 chars, ~200-char overlap)
                               ▼
             [Gemini gemini-embedding-001 (HTTP Batch)]
                   (Batch size: 50, 768-dim)
                               ▼
         [Supabase PostgreSQL pgvector (document_chunks)]
               (Cosine <=> | Scoped by user_id)
```

### Chunking Strategy

* **Target Chunk Size:** $\approx 1,000$ characters with contextual overlap ($\approx 200$ characters).
* **Tenant & Provenance Metadata:** Each row in `document_chunks` stores a tenant-prefixed `id` (`{user_id}_{node_id}`), `user_id`, `filename`, `page_number`, `content`, and its 768-dimensional embedding vector (`extensions.vector(768)`).

---

## 2. Cloud Embedding Generation (`gemini-embedding-001`)

* **Model:** Google `gemini-embedding-001` invoked via `GeminiHTTPEmbeddingFunction` (`batchEmbedContents` endpoint over HTTPS).
* **Dimensions:** `768` (`outputDimensionality: 768`).
* **Batching & Persistence:** Document chunks are embedded in batches of `50` and upserted into Supabase PostgreSQL `document_chunks` with `ON CONFLICT (id) DO UPDATE`, eliminating local disk dependencies and keeping backend containers stateless.

---

## 3. Weighted Clean Hybrid Reciprocal Rank Fusion (RRF) Retrieval

To combine semantic similarity with exact statutory keyword matching while preventing generic prompt words from degrading Rank-1 precision, `VectorDatabase.search()` executes a two-stage tenant-scoped retrieval pipeline:

```text
                [User Query: q + Tenant: user_id]
                               │
                               ▼
           [Embed Query via gemini-embedding-001 (768-d)]
                               │
                               ▼
       [Supabase pgvector Cosine Query (WHERE user_id = %s)]
             Candidate Pool: max(20, n_results * 3)
                               │
            ┌──────────────────┴──────────────────┐
            ▼                                     ▼
   [Dense Rank: r_dense]          [Clean BM25Okapi Scorer]
   (Cosine Distance <=>)          (Regex + Stop-Word Filter)
            │                                     │
            │                                     ▼
            │                     [Sparse Rank: r_sparse]
            └──────────────────┬──────────────────┘
                               ▼
                  [Weighted Clean RRF (k = 60)]
         Score = 0.80/(60 + r_dense) + 0.20/(60 + r_sparse)
                               │
                               ▼
                    [Top-6 Evidence Slices]
                               │
                               ▼
                 [Evidence Context Assembly]
                 Passed to LangGraph Agents
```

### Fusion Mathematics & Tokenization

1. **Clean Tokenization (`_tokenize_clean`):** Strips punctuation using `re.findall(r"[a-z0-9]+", text.lower())` and filters single-character tokens, standard English stop-words, and legal-prompt boilerplate (`"analyze"`, `"clause"`, `"contract"`, `"agreement"`, `"quote"`, `"legal"`, `"risk"`, etc.).
2. **Weighted RRF Formula:** For each candidate chunk $c_i$ in the `pgvector` candidate pool (`pool_size = max(20, n_results * 3)`, i.e., `20` for `top_k = 6`):

$$\text{RRF}_{\text{clean}}(c_i) = \frac{0.80}{60 + \text{rank}_{\text{dense}}(c_i)} + \frac{0.20}{60 + \text{rank}_{\text{BM25,clean}}(c_i)}$$

The top 6 ranked chunks are assembled into a provenance-tagged context block passed to `clause_agent`, `risk_agent`, `judge_agent`, and `verifier_agent`:

```text
[CHUNK {user_id}_{filename}_chunk_3 | Page 4]
Section 14.2: Indemnification...
```

---

## 4. Empirical Retrieval Ablation ($N = 50$ CUAD v1 Contracts)

> **Benchmark Suite:** Evaluated across 50 distinct commercial contracts from CUAD v1 (Hendrycks et al., NeurIPS 2021) indexed in Supabase `pgvector` (`backend/benchmarks/results/phase2b2_weighted_rrf_summary.json`).

| Retrieval Configuration ($N = 50$) | Hit@1 | Hit@3 | Hit@6 | MRR@6 | Mean Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Dense-Only (`pgvector` Cosine)** | `72.0%` | `90.0%` | `96.0%` | `0.8187` | `196.66 ms` |
| **Naive Hybrid RRF (50/50, raw `.split()`)** | `44.0%` | `82.0%` | `96.0%` | `0.6280` | `206.36 ms` |
| **Weighted Clean RRF (75/25 + Stop-Words)** | `62.0%` | `88.0%` | `96.0%` | `0.7647` | `201.22 ms` |
| **Weighted Clean RRF (80/20 + Stop-Words — Production)** | `62.0%` | `90.0%` | `96.0%` | `0.7663` | $\approx$ `201.22 ms` |

* **96.0% Top-6 Recall (`48 / 50` contracts):** The exact lawyer-annotated clause reaches the LangGraph agent context window in 48 of 50 contracts.
* **Stop-Word & Weighting Gain:** Switching from naive 50/50 RRF to 80/20 Weighted Clean RRF recovered `+18.0%` Hit@1 (`44.0%` $\to$ `62.0%`) and `+0.1383` MRR@6 (`0.6280` $\to$ `0.7663`) with only $\approx$ `4.6 ms` of reranking overhead.