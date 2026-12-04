import logging
import re
from typing import TypedDict, List, Dict, Optional, Any
from langgraph.graph import StateGraph, END
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.llm_gateway import llm_gateway
from app.core.legal_presets import build_user_context_block, normalize_user_profile

logger = logging.getLogger("AMALDA_API")

# Strips unverified Westlaw (WL) and LEXIS docket strings
_DOCKET_CITATION_RE = re.compile(
    r",?\s*\b(?:19|20)\d{2}\s+(?:[A-Za-z.\s]{0,25})?(?:WL|LEXIS)\s+\d+(?:\s*\([^)]{0,60}\))?",
    re.IGNORECASE,
)

# Strips unverified reporter citations (e.g., ", 382 A.2d 822 (Del. 1979)", ", 201 Del. Sup. Ct. 2020")
_REPORTER_CITATION_RE = re.compile(
    r",?\s*\b\d{1,4}\s+(?:A\.(?:2d|3d)|F\.(?:2d|3d|4th|Supp\.?(?:\s*2d|\s*3d)?)|U\.S\.|S\.\s*Ct\.|"
    r"N\.E\.(?:2d|3d)|N\.W\.(?:2d|3d)|S\.E\.(?:2d|3d)|S\.W\.(?:2d|3d)|P\.(?:2d|3d)|So\.(?:2d|3d)|"
    r"Del\.(?:\s*Ch\.|\s*Super\.|\s*Sup\.\s*Ct\.)?)\s+\d+(?:\s*\([^)]{0,60}\))?",
    re.IGNORECASE,
)


def _sanitize_unverified_citations(text: str) -> str:
    if not text:
        return text
    cleaned = _DOCKET_CITATION_RE.sub("", text)
    cleaned = _REPORTER_CITATION_RE.sub("", cleaned)
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


class JudgeDecision(BaseModel):
    final_verdict: str = Field(description="The comprehensive legal verdict derived from the context.")
    risk_level: str = Field(description="Must be EXACTLY one of: LOW, MEDIUM, HIGH, CRITICAL")
    risk_percentage: int = Field(description="Integer between 0 and 100 representing the severity of the risk.")
    confidence_score: int = Field(description="Integer between 0 and 100 representing confidence.")
    exposure_type: str = Field(description="Must be exactly: Financial, Termination, Compliance, or General Liability")
    impact: str = Field(description="Must be exactly: High, Medium, or Low")
    likelihood: str = Field(description="Must be exactly: High, Medium, or Low")
    metadata_parties: str = Field(description="The parties involved in the contract. (Use 'Unknown' if not found)")
    metadata_jurisdiction: str = Field(description="The legal jurisdiction. (Use fallback jurisdiction if not found in contract)")
    metadata_governing_law: str = Field(description="The governing law. (Use fallback governing law if not found in contract)")
    original_text: str = Field(description="The exact risky clause from the document.")
    xai_analysis: str = Field(description="Explainable AI reasoning on WHY this is a risk. MUST BE PLAIN TEXT PARAGRAPHS. NO MARKDOWN TABLES.")
    safe_alternative: str = Field(description="A legally sound revision of the clause.")
    strategic_action_plan: str = Field(description="Step-by-step negotiation strategy.")


class VerificationReport(BaseModel):
    is_faithful: bool = Field(description="True if claims generally align with the legal context; False only for massive hallucinations.")
    critique: str = Field(description="If unfaithful, detail the error. If faithful, return 'PASS'.")


class AgentState(TypedDict):
    query: str
    thread_id: Optional[str]
    retrieved_context: str
    conversation_history: List[Dict[str, str]]
    user_profile: Optional[Dict[str, Any]]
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


def _format_history(history: Optional[List[Dict[str, str]]]) -> str:
    """Formats recent short-term thread messages for LLM context injection."""
    if not history:
        return "None (start of conversation)."
    lines = []
    for msg in history[-6:]:
        role = msg.get("role", "user").upper()
        content = _sanitize_unverified_citations(str(msg.get("content", "")).strip())
        if content:
            lines.append(f"{role}: {content[:800]}")
    return "\n".join(lines) if lines else "None (start of conversation)."


standard_retry = retry(
    stop=stop_after_attempt(2),
    wait=wait_exponential(multiplier=1, min=1, max=5),
    retry=retry_if_exception_type(Exception),
    before_sleep=lambda retry_state: logger.warning(
        f"⚠️ Retrying Agent call... Attempt {retry_state.attempt_number}"
    ),
)


@standard_retry
def clause_agent(state: AgentState):
    if state.get("is_deep_dive"):
        return {
            "clause_analysis": "Bypassed for conversational query.",
            "verification_attempts": 0,
            "verification_critique": "",
        }

    user_context = build_user_context_block(state.get("user_profile"))

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert legal Clause Analyzer.
Extract and explain the legal obligations directly relevant to the query.
Base your analysis strictly on the provided Document Context. Do not invent clauses.

{user_context}

Recent Conversation History:
{history}

Document Context:
{context}"""),
        ("human", "{query}"),
    ])

    formatted_prompt = prompt.invoke({
        "user_context": user_context,
        "history": _format_history(state.get("conversation_history")),
        "context": state["retrieved_context"],
        "query": state["query"],
    })

    response = llm_gateway.invoke_with_failover(formatted_prompt, estimated_tokens=1500)

    return {
        "clause_analysis": response.content,
        "verification_attempts": 0,
        "verification_critique": "",
    }


@standard_retry
def risk_agent(state: AgentState):
    if state.get("is_deep_dive"):
        return {"risk_analysis": "Bypassed for conversational query."}

    user_context = build_user_context_block(state.get("user_profile"))

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert Legal Risk Assessor.
Identify liabilities, penalties, or legal exposures based solely on the extracted clauses and context, calibrated to the active jurisdiction and review style below.
Cite contract clauses, statutory provisions, and established legal doctrines ONLY. Do NOT cite case law ("X v. Y"), reporter numbers, or WL/LEXIS dockets unless explicitly named in the Document Context.

{user_context}

Recent Conversation History:
{history}

Document Context:
{context}"""),
        ("human", "{query}"),
    ])

    formatted_prompt = prompt.invoke({
        "user_context": user_context,
        "history": _format_history(state.get("conversation_history")),
        "context": state["retrieved_context"],
        "query": state["query"],
    })

    response = llm_gateway.invoke_with_failover(formatted_prompt, estimated_tokens=1500)
    return {"risk_analysis": response.content}


@standard_retry
def judge_agent(state: AgentState):
    history_text = _format_history(state.get("conversation_history"))
    user_context = build_user_context_block(state.get("user_profile"))
    profile = normalize_user_profile(state.get("user_profile"))

    if state.get("is_deep_dive"):
        sys_prompt = """You are a Senior Legal Counsel advising a client.
Your ONLY job is to execute the user's specific request (e.g., drafting an email, summarizing text, predicting outcomes, answering follow-up questions) using the provided document context and conversation history.

CRITICAL QUALITY & FORMATTING RULES:
1. Do NOT perform a JSON risk audit unless explicitly asked.
2. ZERO CASE-LAW HALLUCINATION POLICY: Cite contract clauses, verified statutory provisions (e.g., UCC, Delaware Code, Indian Contract Act, UCTA), and established legal doctrines ONLY (e.g., mutual assent, consideration, implied covenant of good faith and fair dealing, unconscionability, contra proferentem). NEVER cite judicial case names ("X v. Y"), reporter numbers, or Westlaw/LEXIS dockets unless that exact case appears in the Document Context. Do NOT repeat case names from earlier conversation history.
3. CLEAN FORMATTING: Use clean Markdown headings (###), concise paragraphs, blockquotes (>), and bullet/numbered lists. Avoid raw HTML tags (such as <br>) and avoid complex Markdown tables.
4. Keep your reasoning authoritative, crisp, and directly actionable.

{user_context}

Recent Conversation History:
{history}

Document Context:
{context}

User's Specific Instruction (EXECUTE THIS EXACTLY):
{query}"""

        prompt = ChatPromptTemplate.from_messages([
            ("system", sys_prompt),
            ("human", "Please fulfill my exact instruction."),
        ])

        formatted_prompt = prompt.invoke({
            "user_context": user_context,
            "history": history_text,
            "context": state["retrieved_context"][:5000],
            "query": state["query"],
        })

        response = llm_gateway.invoke_with_failover(formatted_prompt, estimated_tokens=2500)
        clean_verdict = _sanitize_unverified_citations(str(response.content))

        return {
            "final_verdict": clean_verdict,
            "risk_level": "UNKNOWN",
            "risk_percentage": 50,
            "confidence_score": 95,
            "verification_attempts": 1,
            "verification_critique": "PASS",
        }

    sys_prompt = """You are the Lead Legal Judge. Synthesize the analyses into an authoritative final structured verdict calibrated to the active jurisdiction and review style below.

{user_context}

CRITICAL CONSTRAINTS:
1. 'original_text' must be a direct quote from the contract.
2. If the contract explicitly states a governing law or jurisdiction, you MUST use THAT stated law/jurisdiction. Only use the Default Fallback Jurisdiction if the contract is silent.
3. ZERO CASE-LAW HALLUCINATION POLICY: Cite contract clauses, statutory provisions, and established legal doctrines ONLY. NEVER cite judicial case names ("X v. Y"), reporter numbers, or WL/LEXIS dockets unless explicitly present in the contract.
4. DO NOT OUTPUT MARKDOWN TABLES OR HTML TAGS IN ANY JSON FIELD. Use standard plain-text paragraphs only.

Recent Conversation History:
{history}

Clause Analysis: {clause_analysis}
Risk Analysis: {risk_analysis}"""

    if state.get("verification_critique"):
        sys_prompt += (
            "\n\nCRITICAL AUDIT CRITIQUE (Your previous answer failed verification. Fix this minor issue):\n"
            f"{state['verification_critique']}"
        )

    prompt = ChatPromptTemplate.from_messages([
        ("system", sys_prompt),
        ("human", "{query}"),
    ])

    formatted_prompt = prompt.invoke({
        "user_context": user_context,
        "history": history_text,
        "clause_analysis": state["clause_analysis"],
        "risk_analysis": state["risk_analysis"],
        "query": state["query"],
    })

    decision: JudgeDecision = llm_gateway.invoke_with_failover(
        formatted_prompt, schema=JudgeDecision, estimated_tokens=2500
    )

    resolved_jurisdiction = decision.metadata_jurisdiction
    if not resolved_jurisdiction or resolved_jurisdiction.strip().lower() == "unknown":
        resolved_jurisdiction = profile["default_jurisdiction"]

    return {
        "final_verdict": _sanitize_unverified_citations(decision.final_verdict),
        "risk_level": decision.risk_level,
        "risk_percentage": decision.risk_percentage,
        "confidence_score": decision.confidence_score,
        "exposure_type": decision.exposure_type,
        "impact": decision.impact,
        "likelihood": decision.likelihood,
        "metadata_parties": decision.metadata_parties,
        "metadata_jurisdiction": resolved_jurisdiction,
        "metadata_governing_law": decision.metadata_governing_law,
        "original_text": decision.original_text,
        "xai_analysis": _sanitize_unverified_citations(decision.xai_analysis),
        "safe_alternative": decision.safe_alternative,
        "strategic_action_plan": _sanitize_unverified_citations(decision.strategic_action_plan),
        "verification_attempts": state.get("verification_attempts", 0) + 1,
    }


@standard_retry
def verifier_agent(state: AgentState):
    if state.get("is_deep_dive") or state.get("verification_critique") == "PASS":
        return {"verification_critique": ""}

    sys_prompt = """You are a pragmatic Legal Auditor. Ensure the core legal claim does not completely contradict the Context.
Be forgiving of minor paraphrasing or conversational tone.
If reasonably faithful, set is_faithful=True and critique='PASS'."""

    human_prompt = """Judge Verdict: {verdict}
Context: {context}"""

    prompt = ChatPromptTemplate.from_messages([
        ("system", sys_prompt),
        ("human", human_prompt),
    ])

    formatted_prompt = prompt.invoke({
        "context": state["retrieved_context"][:3000],
        "verdict": state["final_verdict"],
    })

    report: VerificationReport = llm_gateway.invoke_with_failover(
        formatted_prompt, schema=VerificationReport, estimated_tokens=1500
    )
    return {"verification_critique": report.critique if not report.is_faithful else ""}


def trust_gate_node(state: AgentState):
    if state.get("verification_critique"):
        return {
            "final_verdict": state.get("final_verdict", "Analysis complete but unverified."),
            "risk_level": state.get("risk_level", "MEDIUM"),
            "risk_percentage": state.get("risk_percentage", 50),
            "confidence_score": 50,
            "verification_critique": "ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE",
        }
    return {}


def should_rejudge(state: AgentState):
    if not state.get("verification_critique") or state.get("is_deep_dive"):
        return "pass"
    if state.get("verification_attempts", 0) >= 2:
        return "trust_gate"
    return "fail_rewrite"


def build_agent_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("clause_agent", clause_agent)
    workflow.add_node("risk_agent", risk_agent)
    workflow.add_node("judge_agent", judge_agent)
    workflow.add_node("verifier_agent", verifier_agent)
    workflow.add_node("trust_gate", trust_gate_node)

    workflow.set_entry_point("clause_agent")
    workflow.add_edge("clause_agent", "risk_agent")
    workflow.add_edge("risk_agent", "judge_agent")
    workflow.add_edge("judge_agent", "verifier_agent")

    workflow.add_conditional_edges(
        "verifier_agent",
        should_rejudge,
        {
            "fail_rewrite": "judge_agent",
            "trust_gate": "trust_gate",
            "pass": "trust_gate",
        },
    )
    workflow.add_edge("trust_gate", END)
    return workflow.compile()