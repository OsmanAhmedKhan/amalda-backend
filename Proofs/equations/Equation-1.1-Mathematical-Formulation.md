# Equation 1.1: Mathematical and Algorithmic Formulations

* **Source Reference:** `backend/app/retrieval/vector_store.py`, `backend/app/agents/graph.py`
* **Empirical Validation:** $N = 50$ CUAD v1 Commercial Contracts

The AMALDA platform combines dense cloud vector embeddings in Supabase `pgvector`, stop-word-filtered BM25 Okapi lexical scoring, Weighted Clean Reciprocal Rank Fusion (`80/20`), structured LLM-based Natural Language Inference (NLI) auditing, and bounded Trust Gate confidence calibration.

---

## 1. Dense Semantic Similarity (Supabase `pgvector` Space)

Given a tenant-scoped query string $q$ (with tenant identifier $u_{\text{id}}$) and a candidate legal document chunk $c_i$, dense vector representations $\mathbf{e}_q, \mathbf{e}_{c_i} \in \mathbb{R}^{d}$ ($d = 768$) are generated via Google's `gemini-embedding-001` API:

$$\mathbf{e}_q = \text{Encoder}_{768}(q), \quad \mathbf{e}_{c_i} = \text{Encoder}_{768}(c_i)$$

Supabase PostgreSQL (`pgvector`) retrieves the top-$P$ candidate pool ($P = \max(20, 3K)$, where $P = 20$ for $K = 6$) strictly filtered by `user_id = u_id` using cosine distance ($d_{\cos}$, operator `<=>`):

$$d_{\cos}(\mathbf{e}_q, \mathbf{e}_{c_i}) = 1 - \frac{\mathbf{e}_q \cdot \mathbf{e}_{c_i}}{\|\mathbf{e}_q\|_2 \|\mathbf{e}_{c_i}\|_2}$$

The corresponding dense semantic similarity is:

$$S_{\text{dense}}(q, c_i) = 1 - d_{\cos}(\mathbf{e}_q, \mathbf{e}_{c_i}) = \cos(\mathbf{e}_q, \mathbf{e}_{c_i})$$

---

## 2. Clean Tokenization & Sparse Lexical Scoring (`BM25Okapi`)

To capture exact statutory terms, defined names, and numerical caps without letting generic prompt boilerplate distort lexical ranking, AMALDA applies a clean tokenizer $\mathcal{T}_{\text{clean}}(\cdot)$ before BM25 scoring:

$$\mathcal{T}_{\text{clean}}(x) = \left[\, t \in \text{RegexAlnum}(\text{Lower}(x)) \;\middle|\; |t| > 1 \land t \notin \mathcal{S}_{\text{stop}} \,\right]$$

where $\mathcal{S}_{\text{stop}}$ filters standard English stop-words and legal-prompt boilerplate (e.g., `"analyze"`, `"clause"`, `"contract"`, `"agreement"`, `"quote"`, `"legal"`, `"risk"`).

Over the top-$P$ candidate pool $\mathcal{P}_q$ returned by `pgvector`, `BM25Okapi` scores each candidate chunk $c_i \in \mathcal{P}_q$ against cleaned query tokens $t \in \mathcal{T}_{\text{clean}}(q)$:

$$\text{Score}_{\text{BM25}}(q, c_i) = \sum_{t \in \mathcal{T}_{\text{clean}}(q)} \text{IDF}(t) \cdot \frac{f(t, c_i) \cdot (k_1 + 1)}{f(t, c_i) + k_1 \cdot \left(1 - b + b \cdot \frac{|c_i|}{\text{avgdl}}\right)}$$

Where:

* $f(t, c_i)$ is the term frequency of cleaned token $t$ in chunk $c_i$.
* $|c_i|$ is the cleaned token length of chunk $c_i$, and $\text{avgdl}$ is the mean token length across $\mathcal{P}_q$.
* $k_1 = 1.5$ regulates term frequency saturation, and $b = 0.75$ controls length normalization.
* Inverse Document Frequency $\text{IDF}(t)$ across the pool of size $P$ is:

$$\text{IDF}(t) = \ln\left(\frac{P - n(t) + 0.5}{n(t) + 0.5} + 1\right)$$

where $n(t)$ is the number of chunks in $\mathcal{P}_q$ containing token $t$.

---

## 3. Weighted Clean Hybrid Reciprocal Rank Fusion (RRF)

To unify dense semantic ranks (`pgvector`) and clean sparse lexical ranks (`BM25Okapi`) while preserving Rank-1 semantic precision, AMALDA applies **Weighted Clean RRF** with smoothing constant $k_{\text{rrf}} = 60$ and fusion weights $w_{\text{dense}} = 0.80$ and $w_{\text{sparse}} = 0.20$:

$$\text{RRF}_{\text{clean}}(c_i) = \frac{w_{\text{dense}}}{k_{\text{rrf}} + \text{rank}_{\text{dense}}(c_i)} + \frac{w_{\text{sparse}}}{k_{\text{rrf}} + \text{rank}_{\text{BM25,clean}}(c_i)}$$

Where $\text{rank}_{\text{dense}}(c_i), \text{rank}_{\text{BM25,clean}}(c_i) \in \{0, 1, \dots, P - 1\}$ are the zero-indexed ordinal ranks within the candidate pool $\mathcal{P}_q$.

The final evidence context passed to the LangGraph multi-agent pipeline is the top-$K$ ($K = 6$) subset:

$$\mathcal{C}^* = \arg\max_{\mathcal{C} \subset \mathcal{P}_q,\; |\mathcal{C}| = 6} \sum_{c \in \mathcal{C}} \text{RRF}_{\text{clean}}(c)$$

> **Empirical Validation ($N = 50$ CUAD v1):** Weighted Clean RRF (`80/20`) achieves **96.0% Hit@6** (`48 / 50`), **90.0% Hit@3**, **62.0% Hit@1**, and **0.7663 MRR@6**—recovering **+18.0% Hit@1** and **+0.1383 MRR@6** over naive `50/50` RRF (`44.0%` Hit@1, `0.6280` MRR@6).

---

## 4. Multi-Agent Entailment & Verification Formulation

Given the structured verdict $\mathcal{D}_{\text{judge}}$ (14-field `JudgeDecision` Pydantic schema) and the truncated source evidence window $\mathcal{C}^*_{[:3000]}$, the `VerifierAgent` executes a structured LLM-as-a-Judge Natural Language Inference (NLI) audit, outputting a `VerificationReport`:

$$\mathcal{V}(\mathcal{D}_{\text{judge}}, \mathcal{C}^*_{[:3000]}) = \left(v,\; \kappa\right)$$

Where:

* $v \in \{0, 1\}$ (`is_faithful: bool`) indicates whether all factual claims and quotes in `final_verdict` are entailed by $\mathcal{C}^*_{[:3000]}$.
* $\kappa$ (`critique: str`) is empty ($\kappa = \text{""}$) when $v = 1$, or contains targeted revision instructions when $v = 0$.

---

## 5. Bounded Self-Correction Reflection & Conditional Routing

Let $r \in \{1, 2\}$ denote the cumulative Judge pass counter (`verification_attempts`), and let $d \in \{0, 1\}$ denote the conversational deep-dive flag (`is_deep_dive`). The LangGraph conditional edge `should_rejudge` routes state $\mathcal{S}$ according to:

$$\delta(\mathcal{S}) = \begin{cases} 
\text{TrustGate} & \text{if } (\kappa = \text{""}) \lor (d = 1) \\
\text{JudgeAgent}(\kappa) & \text{if } (\kappa \neq \text{""}) \land (d = 0) \land (r < 2) \\
\text{TrustGate} & \text{if } (\kappa \neq \text{""}) \land (r \ge 2)
\end{cases}$$

Capping reflection at $r_{\max} = 2$ total Judge passes bounds worst-case latency while still enabling self-correction on **28.0%** (`14 / 50`) of CUAD v1 contracts (mean `1.28` verification attempts per contract).

---

## 6. Trust Gate Confidence Calibration

Let $S_{\text{judge}} \in [0, 100]$ be the integer confidence score emitted by `JudgeDecision`. The final `trust_gate_node` applies a deterministic calibration rule:

$$S_{\text{final}} = \begin{cases} 
S_{\text{judge}} & \text{if } \kappa = \text{""} \quad (\text{Certified}) \\
50 & \text{if } \kappa \neq \text{""} \land r \ge 2 \quad (\text{Tagged: }\texttt{ACCEPTED\_WITH\_WARNINGS\_BY\_TRUST\_GATE})
\end{cases}$$

Across $N = 50$ CUAD v1 contracts, the Trust Gate preserved certified verdicts on **98.0%** (`49 / 50`) of contracts and flagged **2.0%** (`1 / 50` — Contract #25, *Uncapped Liability*) with `confidence_score = 50`.