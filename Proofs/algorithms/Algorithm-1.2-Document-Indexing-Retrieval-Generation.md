# Algorithm 1.2: Multi-Tenant Document Indexing, Weighted Clean RRF Retrieval & Evidence Generation

* **Source Reference:** `backend/app/retrieval/vector_store.py`, `backend/app/parsers/pdf_parser.py`, `backend/app/services/document_processor.py`, `backend/app/workers/db_queue.py`
* **Components:** PyMuPDF (`fitz`), Tesseract OCR, Gemini `gemini-embedding-001` (768-dim HTTP Batch), Supabase PostgreSQL + `pgvector`, Supabase Private Storage, `BM25Okapi`

---

## Algorithmic Specification

### **Algorithm 1.2** Multi-Tenant Document Indexing, Weighted Clean RRF Retrieval & Evidence Generation

**Require:** Raw Document File $D$, Tenant Identifier $u_{\text{id}}$, Target Chunk Size $L \approx 1000$ chars, Overlap $O \approx 200$ chars, Query $q$, Desired Candidates $K = 6$, RRF Constant $k_{\text{rrf}} = 60$, Fusion Weights $w_{\text{dense}} = 0.80,\; w_{\text{sparse}} = 0.20$

**Ensure:** Top-$K$ Evidence-Grounded Context $\mathcal{C}^*$ formatted for Multi-Agent Ingestion

#### **Part I: Offline / Asynchronous Ingestion & Multi-Tenant Indexing Pipeline**

**1:** **procedure** $\mathbf{IngestDocument}(D, u_{\text{id}})$

**2:** $\quad$ Compute cryptographic hash: $h_D \leftarrow \text{SHA256}(D)$

**3:** $\quad$ **if** $\text{SupabaseDB}.\mathbf{ExistsHash}(u_{\text{id}}, h_D)$ **then**

**4:** $\qquad$ **return** $\text{"Document already indexed for tenant (Idempotent bypass)"}$

**5:** $\quad$ **end if**

**6:** $\quad$ Persist raw bytes: $\text{StoragePath} \leftarrow \text{SupabaseStorage}.\mathbf{UploadPrivate}(D, u_{\text{id}}, h_D)$

**7:** $\quad$ Detect MIME type: $M \leftarrow \text{MagicSniff}(D)$

**8:** $\quad$ ExtractedPages $\mathcal{P} \leftarrow \emptyset$

**9:** $\quad$ **for** each page $p \in D$ **do**

**10:** $\qquad$ $T_p \leftarrow \text{PyMuPDF}.\mathbf{ExtractText}(p)$

**11:** $\qquad$ **if** $\text{Length}(T_p) < 50$ **then** $\quad \triangleright$ *Low-density scanned page detected*

**12:** $\qquad\quad$ Image $I_p \leftarrow \text{PyMuPDF}.\mathbf{RenderPixmap}(p)$

**13:** $\qquad\quad$ $T_p \leftarrow \text{TesseractOCR}.\mathbf{ImageToString}(I_p)$

**14:** $\qquad$ **end if**

**15:** $\qquad$ $\mathcal{P} \leftarrow \mathcal{P} \cup \{(p, T_p)\}$

**16:** $\quad$ **end for**

**17:** $\quad$ Chunks $\mathcal{N} \leftarrow \emptyset$

**18:** $\quad$ **for** each $(p, T_p) \in \mathcal{P}$ **do**

**19:** $\qquad$ $\text{SubChunks} \leftarrow \text{SlidingWindowChunker}(T_p, \text{size}=L, \text{overlap}=O)$

**20:** $\qquad$ **for** each chunk $c_j \in \text{SubChunks}$ **do**

**21:** $\qquad\quad$ $\text{cid} \leftarrow u_{\text{id}} \cup \text{"\_"} \cup D.\text{name} \cup \text{"\_chunk\_"} \cup j$

**22:** $\qquad\quad$ $\mathcal{N} \leftarrow \mathcal{N} \cup \{(\text{cid}, c_j, p)\}$

**23:** $\qquad$ **end for**

**24:** $\quad$ **end for**

**25:** $\quad$ **for** each batch $\mathcal{B} \subset \mathcal{N}$ of size $50$ **do**

**26:** $\qquad$ Encode via Gemini HTTP API: $\mathbf{E}_{\mathcal{B}} \leftarrow \text{gemini-embedding-001}(\mathcal{B}.\text{text}, \text{dim}=768)$

**27:** $\qquad$ $\text{SupabasePGVector}.\mathbf{Upsert}(\text{table}=\text{"document\_chunks"}, u_{\text{id}}, D.\text{name}, \mathcal{B}, \mathbf{E}_{\mathcal{B}})$

**28:** $\quad$ **end for**

**29:** $\quad$ $\text{SupabaseDB}.\mathbf{UpdateStatus}(u_{\text{id}}, D, \text{"completed"})$

**30:** **end procedure**

#### **Part II: Online Multi-Tenant Weighted Clean Hybrid Retrieval**

**31:** **procedure** $\mathbf{TokenizeClean}(\text{text})$ $\quad \triangleright$ *Regex Alphanumeric + Stop-Word Filtering*

**32:** $\quad$ $\text{tokens} \leftarrow \text{RegexFindAll}(\text{"[a-z0-9]+"}, \text{Lower}(\text{text}))$

**33:** $\quad$ $\text{filtered} \leftarrow [t \in \text{tokens} \mid |t| > 1 \land t \notin \mathcal{S}_{\text{stop}}]$ $\quad \triangleright$ *Removes English & prompt boilerplate*

**34:** $\quad$ **return** $\text{filtered}$ **if** $|\text{filtered}| > 0$ **else** $\text{tokens}$

**35:** **end procedure**

**36:** **procedure** $\mathbf{HybridRetrieve}(q, u_{\text{id}}, D_{\text{filter}}, K)$

**37:** $\quad$ $\text{PoolSize} \leftarrow \max(20, K \times 3)$ $\quad \triangleright$ *Expand candidate retrieval pool*

**38:** $\quad$ $\mathbf{e}_q \leftarrow \text{gemini-embedding-001}([q], \text{dim}=768)[0]$

**39:** $\quad$ $\triangleright$ *Strict tenant-scoped pgvector cosine distance query ($\texttt{<=>}$)*

**40:** $\quad$ $\text{PoolRows} \leftarrow \text{SupabasePGVector}.\mathbf{QueryCosine}(\mathbf{e}_q, \text{user\_id}=u_{\text{id}}, \text{filenames}=D_{\text{filter}}, \text{limit}=\text{PoolSize})$

**41:** $\quad$ $\text{PoolIDs}, \text{PoolDocs}, \text{PoolMetas} \leftarrow \text{Unpack}(\text{PoolRows})$

**42:** $\quad$ $\text{TokenizedPool} \leftarrow [\mathbf{TokenizeClean}(d) \text{ for } d \in \text{PoolDocs}]$

**43:** $\quad$ $\text{BM25} \leftarrow \text{BM25Okapi}(\text{TokenizedPool})$

**44:** $\quad$ $\text{BM25Scores} \leftarrow \text{BM25}.\mathbf{GetScores}(\mathbf{TokenizeClean}(q))$

**45:** $\quad$ $\text{DenseRanks} \leftarrow \{\text{doc\_id}: \text{rank} \text{ for } \text{rank}, \text{doc\_id} \in \text{Enumerate}(\text{PoolIDs})\}$

**46:** $\quad$ $\text{SparseIndices} \leftarrow \text{Argsort}(\text{BM25Scores})[\text{descending}]$

**47:** $\quad$ $\text{SparseRanks} \leftarrow \{\text{PoolIDs}[i]: \text{rank} \text{ for } \text{rank}, i \in \text{Enumerate}(\text{SparseIndices})\}$

**48:** $\quad$ $\text{HybridScores} \leftarrow \emptyset$

**49:** $\quad$ **for** each $\text{doc\_id} \in \text{PoolIDs}$ **do**

**50:** $\qquad$ $S_{\text{dense}} \leftarrow \frac{w_{\text{dense}}}{k_{\text{rrf}} + \text{DenseRanks}[\text{doc\_id}]}$

**51:** $\qquad$ $S_{\text{sparse}} \leftarrow \frac{w_{\text{sparse}}}{k_{\text{rrf}} + \text{SparseRanks}[\text{doc\_id}]}$

**52:** $\qquad$ $\text{HybridScores}[\text{doc\_id}] \leftarrow S_{\text{dense}} + S_{\text{sparse}}$

**53:** $\quad$ **end for**

**54:** $\quad$ $\text{SortedIDs} \leftarrow \text{SortByScore}(\text{HybridScores})[:K]$

**55:** $\quad$ $\text{ContextString } \mathcal{C}^* \leftarrow \text{""}$

**56:** $\quad$ **for** each $\text{id} \in \text{SortedIDs}$ **do**

**57:** $\qquad$ $\text{ChunkText} \leftarrow \text{PoolDocs}[\text{Index}(\text{id})]$

**58:** $\qquad$ $\text{Page} \leftarrow \text{PoolMetas}[\text{Index}(\text{id})].\text{page}$

**59:** $\qquad$ $\mathcal{C}^* \leftarrow \mathcal{C}^* \cup \text{"[CHUNK "} \cup \text{id} \cup \text{" | Page "} \cup \text{Page} \cup \text{"]\textbackslash n"} \cup \text{ChunkText} \cup \text{"\textbackslash n\textbackslash n"}$

**60:** $\quad$ **end for**

**61:** $\quad$ **return** $\mathcal{C}^*$

**62:** **end procedure**

---

## Empirical Retrieval Telemetry ($N = 50$ CUAD v1 Contracts)

> **Benchmark Suite:** Measured via `backend/benchmarks/run_phase2b2_weighted_rrf.py` across 50 distinct commercial contracts indexed in Supabase `pgvector`.

| Retrieval Strategy | Hit@1 | Hit@3 | Hit@6 | MRR@6 | Mean Latency | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Dense-Only (`pgvector` Cosine)** | `72.0%` | `90.0%` | `96.0%` | `0.8187` | `196.66 ms` | Baseline semantic dense vector retrieval |
| **Naive Hybrid RRF (50/50, raw `.split()`)** | `44.0%` | `82.0%` | `96.0%` | `0.6280` | `206.36 ms` | Degraded by stop-word & boilerplate lexical noise |
| **Weighted Clean RRF (80/20 + Stop-Word Filtering — Production)** | `62.0%` | `90.0%` | `96.0%` | `0.7663` | $\approx$ `201.22 ms` | `+18.0%` Hit@1 and `+0.1383` MRR@6 over naive RRF |