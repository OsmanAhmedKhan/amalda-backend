# Figure 1.13: Mathematical and Algorithmic Formulations

* **Source Reference:** `backend/app/retrieval/vector_store.py`, `backend/app/agents/graph.py`
* **Empirical Validation:** $N = 50$ CUAD v1 Commercial Contracts

The AMALDA mathematical model governs 768-dimensional cloud dense embeddings in Supabase `pgvector`, stop-word-filtered BM25 Okapi lexical scoring, Weighted Clean Reciprocal Rank Fusion (`80/20`), adversarial NLI verification, and bounded Trust Gate confidence calibration.

---

## 1. Dense Semantic Similarity (Supabase `pgvector`)

$$
S_{\text{dense}}(q, c_i) = 1 - d_{\cos}(\mathbf{e}_q, \mathbf{e}_{c_i}) = \frac{\mathbf{e}_q \cdot \mathbf{e}_{c_i}}{\Vert \mathbf{e}_q \Vert_2 \Vert \mathbf{e}_{c_i} \Vert_2}
$$

Where $\mathbf{e}_q, \mathbf{e}_{c_i} \in \mathbb{R}^{768}$ are generated via Google's `gemini-embedding-001` API and queried over a tenant-scoped (`WHERE user_id = u_id`) Top-$P$ candidate pool ($P = \max(20, 3K)$, with $P = 20$ for $K = 6$).

---

## 2. Clean Tokenization & Sparse Lexical Scoring (`BM25Okapi`)

$$
\mathcal{T}_{\text{clean}}(x) = \left[\, t \in \text{RegexAlnum}(\text{Lower}(x)) \;\middle|\; |t| > 1 \land t \notin \mathcal{S}_{\text{stop}} \,\right]
$$

$$
\text{Score}_{\text{BM25}}(q, c_i) = \sum_{t \in \mathcal{T}_{\text{clean}}(q)} \ln\left(\frac{P - n(t) + 0.5}{n(t) + 0.5} + 1\right) \cdot \frac{f(t, c_i) \cdot 2.5}{f(t, c_i) + 1.5 \cdot \left(0.25 + 0.75 \cdot \frac{|c_i|}{\text{avgdl}}\right)}
$$

Where $\mathcal{S}_{\text{stop}}$ removes English stop-words and legal-prompt boilerplate (`"analyze"`, `"clause"`, `"contract"`, `"agreement"`, `"quote"`, `"legal"`, `"risk"`).

---

## 3. Weighted Clean Reciprocal Rank Fusion (RRF — `80/20`)

$$
\text{RRF}_{\text{clean}}(c_i) = \frac{0.80}{60 + \text{rank}_{\text{dense}}(c_i)} + \frac{0.20}{60 + \text{rank}_{\text{BM25,clean}}(c_i)}
$$

Selected top-$6$ evidence context passed to LangGraph:

$$
\mathcal{C}^* = \arg\max_{\mathcal{C} \subset \mathcal{P}_q,\; |\mathcal{C}|=6} \sum_{c \in \mathcal{C}} \text{RRF}_{\text{clean}}(c)
$$

> **Empirical Validation ($N = 50$ CUAD v1 Contracts):** Achieves **96.0% Hit@6**, **90.0% Hit@3**, **62.0% Hit@1**, and **0.7663 MRR@6** ($\approx$ `201.22 ms` mean retrieval latency).

---

## 4. Adversarial NLI Verification & Bounded Reflection (`should_rejudge`)

$$
\mathcal{V}(\mathcal{D}_{\text{judge}}, \mathcal{C}^*_{[:3000]}) = (v,\; \kappa), \quad v \in \{0, 1\}
$$

Let $r \in \{1, 2\}$ be the cumulative Judge pass count (`verification_attempts`) and $d \in \{0, 1\}$ be `is_deep_dive`:

$$
\delta(\mathcal{S}) = \begin{cases} 
\text{TrustGate} & \text{if } (\kappa = \text{""}) \lor (d = 1) \\
\text{JudgeAgent}(\kappa) & \text{if } (\kappa \neq \text{""}) \land (d = 0) \land (r < 2) \\
\text{TrustGate} & \text{if } (\kappa \neq \text{""}) \land (r \ge 2)
\end{cases}
$$

---

## 5. Trust Gate Confidence Calibration

$$
S_{\text{final}} = \begin{cases} 
S_{\text{judge}} & \text{if } \kappa = \text{""} \quad (\text{Certified — } 98.0\% \text{ of } N=50) \\
50 & \text{if } \kappa \neq \text{""} \land r \ge 2 \quad (\texttt{ACCEPTED\_WITH\_WARNINGS\_BY\_TRUST\_GATE} \text{ — } 2.0\%)
\end{cases}
$$