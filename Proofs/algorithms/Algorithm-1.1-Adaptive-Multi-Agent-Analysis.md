# Algorithm 1.1: Adaptive Multi-Agent Legal Document Analysis

* **Source Reference:** `backend/app/agents/graph.py` (`build_agent_graph`, `clause_agent`, `risk_agent`, `judge_agent`, `verifier_agent`, `trust_gate_node`, `should_rejudge`)
* **Framework:** LangGraph `StateGraph`, Pydantic v2 schemas (`JudgeDecision` — 14 fields; `VerificationReport` — 2 fields), `EnterpriseLLMGateway` (`Groq`, `Gemini`, `OpenRouter`, `Cloudflare`)

---

## Algorithmic Specification


**Algorithm 1.1** Adaptive Multi-Agent Legal Document Analysis
---
**Require:** Query string $q$, Retrieved Context string $\mathcal{C}^*$ (Top-6 chunks), Conversation History $\mathcal{H}$, Deep-Dive flag $d \in \{\mathbf{True}, \mathbf{False}\}$  
**Ensure:** Final State $\mathcal{S}_{\text{final}}$ containing validated legal verdict, risk assessment, XAI rationale, safe revision, action plan, and calibrated confidence score
---

**1:** Initialize State $\mathcal{S} \leftarrow \text{AgentState}(\text{query} = q,\, \text{retrieved\_context} = \mathcal{C}^*,\, \text{conversation\_history} = \mathcal{H},\, \text{is\_deep\_dive} = d,\, \text{verification\_attempts} = 0,\, \text{verification\_critique} = \text{""})$  
**2:** Format recent short-term memory $\mathcal{H}_{\text{fmt}} \leftarrow \text{FormatHistory}(\mathcal{H}_{[-6:]})$ $\quad \triangleright$ *Last 6 turns, max 800 chars/turn*  

**3:** **procedure** $\mathbf{ClauseAgent}(\mathcal{S})$ $\quad \triangleright$ *Node 1: Extract Contractual Clauses*  
**4:** $\quad$ **if** $\mathcal{S}[\text{"is\_deep\_dive"}] = \mathbf{True}$ **then**  
**5:** $\qquad$ $\mathcal{S}[\text{"clause\_analysis"}] \leftarrow \text{"Bypassed for conversational query."}$  
**6:** $\qquad$ **return** $\mathcal{S}$  
**7:** $\quad$ **end if**  
**8:** $\quad$ Formulate prompt $P_{\text{clause}}$ from $\mathcal{H}_{\text{fmt}}$, $\mathcal{C}^*$, and $q$  
**9:** $\quad$ $\mathcal{R}_{\text{clause}} \leftarrow \text{EnterpriseLLMGateway}.\mathbf{InvokeWithFailover}(P_{\text{clause}},\, \text{tokens} = 1500)$  
**10:** $\quad$ $\mathcal{S}[\text{"clause\_analysis"}] \leftarrow \mathcal{R}_{\text{clause}}.\text{content}$  
**11:** $\quad$ **return** $\mathcal{S}$  
**12:** **end procedure**  

**13:** **procedure** $\mathbf{RiskAgent}(\mathcal{S})$ $\quad \triangleright$ *Node 2: Identify Statutory and Financial Liabilities*  
**14:** $\quad$ **if** $\mathcal{S}[\text{"is\_deep\_dive"}] = \mathbf{True}$ **then**  
**15:** $\qquad$ $\mathcal{S}[\text{"risk\_analysis"}] \leftarrow \text{"Bypassed for conversational query."}$  
**16:** $\qquad$ **return** $\mathcal{S}$  
**17:** $\quad$ **end if**  
**18:** $\quad$ Formulate prompt $P_{\text{risk}}$ from $\mathcal{H}_{\text{fmt}}$, $\mathcal{C}^*$, and $q$  
**19:** $\quad$ $\mathcal{R}_{\text{risk}} \leftarrow \text{EnterpriseLLMGateway}.\mathbf{InvokeWithFailover}(P_{\text{risk}},\, \text{tokens} = 1500)$  
**20:** $\quad$ $\mathcal{S}[\text{"risk\_analysis"}] \leftarrow \mathcal{R}_{\text{risk}}.\text{content}$  
**21:** $\quad$ **return** $\mathcal{S}$  
**22:** **end procedure**  

**23:** **procedure** $\mathbf{JudgeAgent}(\mathcal{S})$ $\quad \triangleright$ *Node 3: Synthesize Structured Legal Verdict*  
**24:** $\quad$ **if** $\mathcal{S}[\text{"is\_deep\_dive"}] = \mathbf{True}$ **then**  
**25:** $\qquad$ Formulate conversational prompt $P_{\text{conv}}$ from $\mathcal{H}_{\text{fmt}}$, $\mathcal{C}^*_{[:5000]}$, and $q$  
**26:** $\qquad$ $\mathcal{R}_{\text{conv}} \leftarrow \text{EnterpriseLLMGateway}.\mathbf{InvokeWithFailover}(P_{\text{conv}},\, \text{tokens} = 2500)$  
**27:** $\qquad$ Set $\mathcal{S}[\text{"final\_verdict"}] \leftarrow \mathcal{R}_{\text{conv}}.\text{content}$, $\mathcal{S}[\text{"verification\_attempts"}] \leftarrow 1$, $\mathcal{S}[\text{"verification\_critique"}] \leftarrow \text{"PASS"}$  
**28:** $\qquad$ **return** $\mathcal{S}$  
**29:** $\quad$ **end if**  
**30:** $\quad$ Build system prompt $P_{\text{judge}}$ from $\mathcal{H}_{\text{fmt}}$, $\mathcal{S}[\text{"clause\_analysis"}]$, and $\mathcal{S}[\text{"risk\_analysis"}]$  
**31:** $\quad$ **if** $\mathcal{S}[\text{"verification\_critique"}] \neq \text{""}$ **then**  
**32:** $\qquad$ Append critique feedback: $P_{\text{judge}} \leftarrow P_{\text{judge}} \cup \mathcal{S}[\text{"verification\_critique"}]$  
**33:** $\quad$ **end if**  
**34:** $\quad$ $\mathcal{D}_{\text{judge}} \leftarrow \text{EnterpriseLLMGateway}.\mathbf{InvokeWithFailover}(P_{\text{judge}},\, \text{schema} = \text{JudgeDecision},\, \text{tokens} = 2500)$  
**35:** $\quad$ Update $\mathcal{S}$ with 14 structured fields from $\mathcal{D}_{\text{judge}}$  
**36:** $\quad$ $\mathcal{S}[\text{"verification\_attempts"}] \leftarrow \mathcal{S}[\text{"verification\_attempts"}] + 1$  
**37:** $\quad$ **return** $\mathcal{S}$  
**38:** **end procedure**  

**39:** **procedure** $\mathbf{VerifierAgent}(\mathcal{S})$ $\quad \triangleright$ *Node 4: Natural Language Inference (NLI) Audit*  
**40:** $\quad$ **if** $\mathcal{S}[\text{"is\_deep\_dive"}] = \mathbf{True}$ **or** $\mathcal{S}[\text{"verification\_critique"}] = \text{"PASS"}$ **then**  
**41:** $\qquad$ $\mathcal{S}[\text{"verification\_critique"}] \leftarrow \text{""}$  
**42:** $\qquad$ **return** $\mathcal{S}$  
**43:** $\quad$ **end if**  
**44:** $\quad$ Formulate audit prompt $P_{\text{audit}}$ comparing $\mathcal{S}[\text{"final\_verdict"}]$ against $\mathcal{C}^*_{[:3000]}$  
**45:** $\quad$ $\mathcal{V}_{\text{report}} \leftarrow \text{EnterpriseLLMGateway}.\mathbf{InvokeWithFailover}(P_{\text{audit}},\, \text{schema} = \text{VerificationReport},\, \text{tokens} = 1500)$  
**46:** $\quad$ **if** $\mathcal{V}_{\text{report}}.\text{is\_faithful} = \mathbf{True}$ **then**  
**47:** $\qquad$ $\mathcal{S}[\text{"verification\_critique"}] \leftarrow \text{""}$  
**48:** $\quad$ **else**  
**49:** $\qquad$ $\mathcal{S}[\text{"verification\_critique"}] \leftarrow \mathcal{V}_{\text{report}}.\text{critique}$  
**50:** $\quad$ **end if**  
**51:** $\quad$ **return** $\mathcal{S}$  
**52:** **end procedure**  

**53:** **procedure** $\mathbf{ShouldRejudge}(\mathcal{S})$ $\quad \triangleright$ *Conditional Edge Routing for Reflection Loop*  
**54:** $\quad$ **if** $\mathcal{S}[\text{"verification\_critique"}] = \text{""}$ **or** $\mathcal{S}[\text{"is\_deep\_dive"}] = \mathbf{True}$ **then**  
**55:** $\qquad$ **return** $\mathbf{pass} \to \mathbf{TrustGate}(\mathcal{S})$  
**56:** $\quad$ **else if** $\mathcal{S}[\text{"verification\_attempts"}] \ge 2$ **then**  
**57:** $\qquad$ **return** $\mathbf{trust\_gate} \to \mathbf{TrustGate}(\mathcal{S})$ $\quad \triangleright$ *Max 2 Judge passes reached*  
**58:** $\quad$ **else**  
**59:** $\qquad$ **return** $\mathbf{fail\_rewrite} \to \mathbf{JudgeAgent}(\mathcal{S})$ $\quad \triangleright$ *Trigger Reflection Rewrite*  
**60:** $\quad$ **end if**  
**61:** **end procedure**  

**62:** **procedure** $\mathbf{TrustGate}(\mathcal{S})$ $\quad \triangleright$ *Node 5: Confidence Calibration & Warning Flagging*  
**63:** $\quad$ **if** $\mathcal{S}[\text{"verification\_critique"}] \neq \text{""}$ **then**  
**64:** $\qquad$ $\triangleright$ *Unresolved critique after 2 Judge passes: preserve verdict with calibrated confidence*  
**65:** $\qquad$ $\mathcal{S}[\text{"confidence\_score"}] \leftarrow 50$  
**66:** $\qquad$ $\mathcal{S}[\text{"verification\_critique"}] \leftarrow \text{"ACCEPTED\_WITH\_WARNINGS\_BY\_TRUST\_GATE"}$  
**67:** $\quad$ **end if**  
**68:** $\quad$ **return** $\mathcal{S}$  
**69:** **end procedure**  

**70:** **Main Execution Flow:**  
**71:** $\mathbf{ClauseAgent}(\mathcal{S}) \to \mathbf{RiskAgent}(\mathcal{S}) \to \mathbf{JudgeAgent}(\mathcal{S}) \to \mathbf{VerifierAgent}(\mathcal{S})$  
**72:** **while** $\mathbf{ShouldRejudge}(\mathcal{S}) = \mathbf{fail\_rewrite}$ **do**  
**73:** $\quad$ $\mathbf{JudgeAgent}(\mathcal{S}) \to \mathbf{VerifierAgent}(\mathcal{S})$  
**74:** **end while**  
**75:** $\mathcal{S}_{\text{final}} \leftarrow \mathbf{TrustGate}(\mathcal{S}) \to \mathbf{END}$  
**76:** **return** $\mathcal{S}_{\text{final}}$

---

## Empirical Execution Telemetry ($N = 50$ CUAD v1 Contracts)

> **Benchmark Suite:** Measured via `backend/benchmarks/run_phase3_ablation.py` across 50 distinct commercial contracts.

| Metric | Observed Result | Notes |
| :--- | :--- | :--- |
| **Mean Verification Attempts** | `1.28` passes / contract | Average Judge-Verifier iterations per run |
| **Self-Correction Rate** | `28.0%` (`14 / 50` contracts) | Conditional edge `fail_rewrite` triggered |
| **Trust Gate Flag Rate** | `2.0%` (`1 / 50` contracts) | Flagged `ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE` (Contract #25, *Uncapped Liability*; calibrated to `confidence_score = 50`) |
| **Quote Groundedness** | `94.0%` | Consistent across Mode 2 & Mode 3 |
| **CUAD Ground-Truth Recall** | `88.0%` vs. `82.0%` | Mode 2 (No Verifier) vs. Mode 3 (Full + Verifier) |
| **End-to-End Latency** | `24.91 s` median (`40.56 s` mean) | Full pipeline, including upstream provider failover cooldowns |