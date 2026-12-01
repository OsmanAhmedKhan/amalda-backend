# Multi-Agent Implementation Source Code Analysis

* **Files Analyzed:**
  * `backend/app/agents/graph.py`
  * `backend/app/schemas/api_models.py`
  * `backend/app/core/llm_gateway.py`
* **Empirical Validation:** $N = 50$ CUAD v1 Commercial Contracts (`backend/benchmarks/results/phase3_ablation_summary.json`)

---

## 1. LangGraph StateGraph Compilation & Routing

`graph.py` compiles a stateful 5-node `StateGraph` (`build_agent_graph()`) with a bounded adversarial reflection cycle and a conversational fast-path:

* **Entry Point:** `clause_agent` (resets `verification_attempts = 0`; bypassed when `is_deep_dive = True`).
* **Sequential Edges:** `clause_agent` $\to$ `risk_agent` $\to$ `judge_agent` $\to$ `verifier_agent`
  * Both `clause_agent` and `risk_agent` consume the Top-6 Weighted Clean RRF evidence chunks and the sliding short-term thread window (`history[-6:]`).
  * `judge_agent` synthesizes the structured **14-field `JudgeDecision`** Pydantic v2 payload and increments `verification_attempts += 1`.
  * `verifier_agent` executes an isolated Natural Language Inference (NLI) audit of `final_verdict` against the truncated source evidence window (`context[:3000]`), returning a `VerificationReport` (`is_faithful: bool`, `critique: str`).
* **Conditional Edge (`should_rejudge`):** Inspects `critique`, `is_deep_dive`, and `verification_attempts`:
  * Empty critique (`critique == ""`) **or** `is_deep_dive == True` $\to$ routes to `trust_gate` (`pass`).
  * Non-empty critique **and** `verification_attempts < 2` $\to$ loops back to `judge_agent` (`fail_rewrite`).
  * Non-empty critique **and** `verification_attempts >= 2` $\to$ routes to `trust_gate` (bounded 2-pass cap reached).
* **Exit Node:** `trust_gate` $\to$ `END`.

---

## 2. Shared State & Structured Pydantic Schemas

* **`AgentState` (`TypedDict`):** Carries `query`, `context`, `history` (last 6 messages), `is_deep_dive`, `clause_analysis`, `risk_assessment`, `judge_decision`, `critique`, and `verification_attempts`.
* **`JudgeDecision` (14-Field Pydantic v2 Schema):** Enforces deterministic JSON output containing `final_verdict`, `risk_level`, `risk_percentage`, `confidence_score` (`0–100`), `exposure_type`, `impact`, `likelihood`, `metadata_parties`, `metadata_jurisdiction`, `metadata_governing_law`, `original_text` (verbatim grounded quote), `xai_analysis`, `safe_alternative`, and `strategic_action_plan`.
* **`VerificationReport`:** Captures `is_faithful` (`bool`) and `critique` (`str`).

All LLM invocations inside the graph are dispatched via `EnterpriseLLMGateway.invoke_with_failover()` across four cloud providers (**Groq**, **Google Gemini**, **OpenRouter**, and **Cloudflare Workers AI**) with automated rate-limit cooldown routing (`100.0%` completion across $N = 50$ CUAD v1 contracts).

---

## 3. Dynamic Critique Injection (Bounded Self-Correction)

When `verifier_agent` detects an unentailed assertion or unsupported quote on Pass 1, `should_rejudge` routes state back to `judge_agent` and injects the critique directly into the Judge's system prompt:

```python
if state.get("critique"):
    sys_prompt += (
        "\n\nCRITICAL AUDIT CRITIQUE (Your previous answer failed verification. "
        f"Resolve these issues immediately):\n{state['critique']}"
    )
```

This enables targeted self-correction without discarding valid retrieved evidence. Across $N = 50$ CUAD v1 contracts, the Verifier triggered Judge rewrites on **28.0%** (`14 / 50`) of contracts (mean `1.28` verification attempts per contract).

---

## 4. Deterministic Trust Gate Calibration

Rather than discarding the analysis on an unresolved second pass, `trust_gate_node()` applies a deterministic confidence calibration rule before sealing the final SSE payload:

* **Certified Pass (`critique == ""`):** Retains the Judge's `confidence_score` unchanged (`98.0%`, `49 / 50` contracts).
* **Unresolved After 2 Passes (`critique != ""` and `verification_attempts >= 2`):** Preserves the structured verdict, calibrates `confidence_score = 50`, and tags the audit metadata with `"ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE"` (`2.0%`, `1 / 50` — Contract #25, *Uncapped Liability*).

---

## 5. Empirical Ablation Verification ($N = 50$ CUAD v1)

| Pipeline Mode | Quote Groundedness | CUAD GT Recall | Self-Correction / Flags | Median Latency |
| :--- | :--- | :--- | :--- | :--- |
| **Single-LLM RAG Baseline** | `96.0%` | `84.0%` | — | `3.60 s` |
| **AMALDA (No Verifier)** | `94.0%` | `88.0%` (`+4.0%`) | — | `17.30 s` |
| **AMALDA Full (+ Verifier & Trust Gate)** | `94.0%` | `82.0%` | `28.0%` rewrites (`14/50`), `2.0%` flags (`1/50`) | `24.91 s` |