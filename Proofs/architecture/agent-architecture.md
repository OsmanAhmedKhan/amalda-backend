# Agent Architecture: LangGraph Multi-Agent Orchestration & Reflection Loop

* **Source Reference:** `backend/app/agents/graph.py`
* **Framework:** LangGraph `StateGraph`, Pydantic v2 (`JudgeDecision`, `VerificationReport`), `EnterpriseLLMGateway` (`Groq`, `Gemini`, `OpenRouter`, `Cloudflare`)

---

## 1. Agent State Definition (`AgentState`)

The typed state dictionary passed across all 5 LangGraph nodes tracks retrieval context, short-term conversation memory, conversational bypass state (`is_deep_dive`), structured legal outputs, and verification loop metadata:

```python
class AgentState(TypedDict):
    query: str
    thread_id: Optional[str]
    retrieved_context: str
    conversation_history: List[Dict[str, str]]
    clause_analysis: str
    risk_analysis: str
    is_deep_dive: bool
    final_verdict: str
    risk_level: str
    risk_percentage: int
    confidence_score: int
    exposure_type: str
    impact: str
    likelihood: str
    metadata_parties: str
    metadata_jurisdiction: str
    metadata_governing_law: str
    original_text: str
    xai_analysis: str
    safe_alternative: str
    strategic_action_plan: str
    verification_attempts: int
    verification_critique: str
```

---

## 2. Multi-Agent Execution Topology

```text
                                  ┌──────────────────┐
                                  │   User Query     │
                                  └────────┬─────────┘
                                           │
                                  ┌────────▼─────────┐
                                  │   Clause Agent   │  (Bypassed if is_deep_dive=True)
                                  └────────┬─────────┘
                                           │
                                  ┌────────▼─────────┐
                                  │    Risk Agent    │  (Bypassed if is_deep_dive=True)
                                  └────────┬─────────┘
                                           │
                                  ┌────────▼─────────┐
                    ┌────────────►│   Judge Agent    │  (14-field JudgeDecision JSON)
                    │             └────────┬─────────┘
                    │                      │
            Reflection Loop                │
             (Attempts < 2)       ┌────────▼─────────┐
                    │             │  Verifier Agent  │  (VerificationReport NLI Audit)
                    │             └────────┬─────────┘
                    │                      │
                    └────── [fail_rewrite]─┴─── [pass / trust_gate] ─┐
                                                                     │
                                                           ┌─────────▼────────┐
                                                           │    Trust Gate    │
                                                           └─────────┬────────┘
                                                                     │
                                                           ┌─────────▼────────┐
                                                           │   Final Verdict  │
                                                           │  (SSE Complete)  │
                                                           └──────────────────┘
```

---

## 3. Node Responsibilities & Guardrails

All LLM-invoking nodes are wrapped with `@standard_retry` (`tenacity`, up to 2 attempts with exponential backoff) and route through `llm_gateway.invoke_with_failover()`. Recent thread history is formatted via `_format_history()` (last 6 messages, capped at 800 characters per message).

### 1. Clause Agent (`clause_agent`)
* Extracts and explains contractual obligations directly relevant to the user query, grounded strictly in `retrieved_context`.
* Resets `verification_attempts = 0` and clears `verification_critique`.
* **Conversational Bypass:** If `is_deep_dive=True`, skips extraction and passes control forward.

### 2. Risk Agent (`risk_agent`)
* Identifies liabilities, penalties, and legal exposures based on `retrieved_context` and recent conversation history.
* **Conversational Bypass:** If `is_deep_dive=True`, skips risk analysis.

### 3. Judge Agent (`judge_agent`)
* **Audit Mode (`is_deep_dive=False`):** Synthesizes `clause_analysis` and `risk_analysis` into the 14-field `JudgeDecision` Pydantic schema (`final_verdict`, `risk_level`, `risk_percentage`, `confidence_score`, `exposure_type`, `impact`, `likelihood`, `metadata_parties`, `metadata_jurisdiction`, `metadata_governing_law`, `original_text`, `xai_analysis`, `safe_alternative`, `strategic_action_plan`).
  * If `verification_critique` is populated from a failed verification pass, the critique is appended to the system prompt to force targeted revision.
  * Increments `verification_attempts` by `1`.
* **Conversational Mode (`is_deep_dive=True`):** Executes direct user instructions (e.g., drafting emails, follow-up Q&A) in plain Markdown using `retrieved_context[:5000]`, sets `verification_attempts = 1`, and sets `verification_critique = "PASS"`.

### 4. Verifier Agent (`verifier_agent`)
* Acts as a pragmatic Legal Auditor, checking `final_verdict` against `retrieved_context[:3000]`.
* Emits a structured `VerificationReport` (`is_faithful: bool`, `critique: str`).
* Returns an empty `verification_critique` when `is_faithful=True`, or passes the critique string back into state when `is_faithful=False`.
* Bypassed when `is_deep_dive=True` or `verification_critique == "PASS"`.

### 5. Conditional Edge Routing (`should_rejudge`)
* If `verification_critique` is empty or `is_deep_dive=True` $\to$ routes to `"pass"` (`trust_gate`).
* If `verification_attempts >= 2` $\to$ routes to `"trust_gate"` (caps total Judge passes at 2 to bound latency and token usage).
* Otherwise $\to$ routes to `"fail_rewrite"` (`judge_agent`) to execute the reflection rewrite.

### 6. Trust Gate Node (`trust_gate_node`)
* If `verification_critique` is still non-empty after 2 Judge passes, preserves the verdict while calibrating `confidence_score = 50` and tagging `verification_critique = "ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE"`.
* If verification passed cleanly, leaves the certified `JudgeDecision` unmodified and terminates at `END`.

---

## 4. Empirical Ablation Telemetry ($N = 50$ CUAD v1 Contracts)

> **Benchmark Suite:** Measured via `backend/benchmarks/run_phase3_ablation.py` across 50 distinct commercial contracts.

| Pipeline Mode ($N = 50$) | Quote Groundedness | CUAD GT Recall | Mean Confidence | Self-Correction / Flags | Median Latency | Mean Latency |
| :--- | :---: | :---: | :---: | :--- | :---: | :---: |
| **Single-LLM RAG Baseline** | `96.0%` | `84.0%` | `90.32` | — | `3.60 s` | `7.04 s` |
| **AMALDA (No Verifier)** | `94.0%` | `88.0%` | `90.64` | — | `17.30 s` | `34.38 s` |
| **AMALDA Full (+ Verifier & Trust Gate)** | `94.0%` | `82.0%` | `90.00` | `28.0%` rewrites (`14/50`), `2.0%` Trust Gate flags (`1/50`) | `24.91 s` | `40.56 s` |

* **Mean Verification Attempts:** `1.28` passes per contract.
* **Trust Gate Activation:** Triggered on 1 of 50 contracts (Contract #25, *Uncapped Liability*), downgrading `confidence_score` to `50` with warning status.