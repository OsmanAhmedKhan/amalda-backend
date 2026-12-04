"""
AMALDA Legal — Jurisdiction, Review Style & Counsel Persona Presets
===================================================================
Dynamically adapts the 5-node LangGraph pipeline to the authenticated user's
configured jurisdiction, review strictness, and professional identity.
"""

from typing import Any, Dict, Optional

JURISDICTION_PRESETS: Dict[str, Dict[str, str]] = {
    "India": {
        "governing_law": "Indian Contract Act, 1872",
        "statutes": (
            "Indian Contract Act, 1872 (Sections 23, 27, 73, 74 on public policy, restraint of trade, "
            "and liquidated damages), Specific Relief Act, 1963, Arbitration and Conciliation Act, 1996, "
            "and Digital Personal Data Protection Act, 2023."
        ),
        "focus": (
            "Flag unilateral termination without cause, non-compete clauses void under Section 27, "
            "unreasonable penalty clauses under Section 74, and one-sided arbitration appointment clauses "
            "invalidated by Supreme Court of India precedent (e.g., Perkins Eastman)."
        ),
    },
    "United States": {
        "governing_law": "US Commercial & Contract Law (UCC / Restatement 2d of Contracts)",
        "statutes": (
            "Uniform Commercial Code (UCC), Restatement (Second) of Contracts, Federal Arbitration Act, "
            "and applicable state commercial standards (Delaware / New York / California)."
        ),
        "focus": (
            "Flag uncapped consequential damages, broad indemnification without fault qualifiers, "
            "automatic renewal traps, unilateral IP assignment, jury trial waivers, and non-compete "
            "enforceability limits."
        ),
    },
    "United Kingdom": {
        "governing_law": "Laws of England and Wales",
        "statutes": (
            "Unfair Contract Terms Act 1977 (UCTA), Consumer Rights Act 2015, Sale of Goods Act 1979, "
            "Supply of Goods and Services Act 1982, and UK GDPR / Data Protection Act 2018."
        ),
        "focus": (
            "Flag exclusion clauses failing the UCTA reasonableness test, unenforceable penalty clauses "
            "under Cavendish Square Holding BV v Makdessi, entire agreement traps, and uncapped indemnities."
        ),
    },
    "European Union": {
        "governing_law": "European Union Commercial & Data Protection Framework",
        "statutes": (
            "General Data Protection Regulation (GDPR), EU Digital Services / AI regulatory standards, "
            "Unfair Contract Terms Directive, and civil-law good faith principles."
        ),
        "focus": (
            "Flag missing Data Processing Agreement (DPA) terms, unlawful cross-border data transfers, "
            "disproportionate liability caps, and clauses violating mandatory EU statutory protections."
        ),
    },
    "Singapore": {
        "governing_law": "Laws of the Republic of Singapore",
        "statutes": (
            "Unfair Contract Terms Act (Cap. 396), Contracts (Rights of Third Parties) Act, "
            "Personal Data Protection Act 2012 (PDPA), and SIAC Arbitration Rules."
        ),
        "focus": (
            "Flag unreasonable liability exclusions under UCTA, ambiguous SIAC arbitration clauses, "
            "PDPA data-handling gaps, and restraint-of-trade provisions lacking legitimate proprietary interest."
        ),
    },
    "International": {
        "governing_law": "International Commercial Law (UNIDROIT / CISG Principles)",
        "statutes": (
            "UNIDROIT Principles of International Commercial Contracts, UN Convention on Contracts for "
            "the International Sale of Goods (CISG), and New York Convention on Arbitral Awards."
        ),
        "focus": (
            "Flag missing governing law or dispute resolution venue, currency/force majeure ambiguity, "
            "cross-border enforcement barriers, and asymmetric termination or indemnity obligations."
        ),
    },
}

REVIEW_STYLE_PRESETS: Dict[str, Dict[str, str]] = {
    "strict": {
        "label": "Strict",
        "instruction": (
            "Apply a STRICT, conservative legal audit. Flag every ambiguous phrase, missing cap, "
            "implied liability, or one-sided obligation. Score risk conservatively (err on the higher side) "
            "and draft protective, airtight safe alternative clauses."
        ),
    },
    "balanced": {
        "label": "Balanced",
        "instruction": (
            "Apply a BALANCED, standard commercial legal review. Focus on material legal and financial "
            "exposures while proposing commercially reasonable, mutually acceptable redlines."
        ),
    },
    "commercial": {
        "label": "Focused",
        "instruction": (
            "Apply a FOCUSED, deal-oriented commercial review. Ignore minor boilerplate friction and "
            "concentrate strictly on high-impact deal-breakers (uncapped liability, IP loss, abrupt "
            "termination, or statutory invalidity) with concise, fast-to-close revisions."
        ),
    },
}


def normalize_user_profile(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    data = raw if isinstance(raw, dict) else {}
    jurisdiction = str(data.get("default_jurisdiction") or "India").strip()
    if jurisdiction not in JURISDICTION_PRESETS:
        jurisdiction = "India"

    sensitivity = str(data.get("risk_sensitivity") or "balanced").strip().lower()
    if sensitivity not in REVIEW_STYLE_PRESETS:
        sensitivity = "balanced"

    return {
        "full_name": str(data.get("full_name") or "").strip(),
        "job_title": str(data.get("job_title") or "").strip(),
        "organization": str(data.get("organization") or "").strip(),
        "default_jurisdiction": jurisdiction,
        "risk_sensitivity": sensitivity,
        "include_citations": bool(data.get("include_citations", True)),
    }


def build_user_context_block(raw_profile: Optional[Dict[str, Any]]) -> str:
    """Formats the active user's jurisdiction, review style, and counsel identity for LLM prompts."""
    profile = normalize_user_profile(raw_profile)
    j_key = profile["default_jurisdiction"]
    s_key = profile["risk_sensitivity"]

    j_preset = JURISDICTION_PRESETS[j_key]
    s_preset = REVIEW_STYLE_PRESETS[s_key]

    counsel_parts = []
    if profile["full_name"]:
        counsel_parts.append(profile["full_name"])
    if profile["job_title"]:
        counsel_parts.append(profile["job_title"])
    if profile["organization"]:
        counsel_parts.append(profile["organization"])
    counsel_identity = " | ".join(counsel_parts) if counsel_parts else "Legal Counsel"

    return (
        "ACTIVE COUNSEL & LEGAL FRAMEWORK CONFIGURATION:\n"
        f"- Counsel Identity: {counsel_identity}\n"
        "- STRICT GOVERNING LAW PRECEDENCE RULE: First check if the contract explicitly states a Governing Law "
        "or Jurisdiction (e.g., State of Delaware, New York, England & Wales, India, Singapore). "
        "If the contract explicitly names a governing law, you MUST analyze the contract strictly under THAT stated law "
        "and cite its actual statutes/precedents—NEVER override an explicit governing law clause with the fallback below.\n"
        f"- Fallback Jurisdiction (ONLY if the contract is silent on governing law): {j_key} ({j_preset['governing_law']})\n"
        f"- Fallback Statutory Reference: {j_preset['statutes']}\n"
        f"- Fallback Audit Priorities: {j_preset['focus']}\n"
        f"- Review Style ({s_preset['label']}): {s_preset['instruction']}\n"
        "- Drafting & Sign-Off Rule: Sign off using ONLY the exact Counsel Identity provided above. "
        "NEVER invent, guess, or fabricate email addresses, phone numbers, or physical addresses (such as "
        "'@amaldapartners.com' or '+1 555-...'). If a formal notice or letter requires contact details not provided "
        "above, omit them or use clean bracketed placeholders like '[Email Address]'."
    )