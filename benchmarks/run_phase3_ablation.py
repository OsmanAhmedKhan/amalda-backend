import csv
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate

# Ensure backend/ is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env", override=False)

from app.agents.graph import (
    JudgeDecision,
    clause_agent,
    judge_agent,
    risk_agent,
    should_rejudge,
    trust_gate_node,
    verifier_agent,
)
from app.core.llm_gateway import llm_gateway
from app.retrieval.vector_store import VectorDatabase

MANIFEST_PATH = Path(__file__).resolve().parent / "data" / "cuad_50_manifest.json"
RESULTS_DIR = Path(__file__).resolve().parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

CHECKPOINT_PATH = RESULTS_DIR / "phase3_checkpoint.jsonl"
CSV_OUT = RESULTS_DIR / "phase3_ablation_results.csv"
SUMMARY_OUT = RESULTS_DIR / "phase3_ablation_summary.json"

BENCHMARK_USER_ID = "scopus_eval_cuad50"
TOP_K = 6
CONTRACT_SLEEP_SEC = 12.0


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", str(text).lower())).strip()


def is_quote_grounded(quote: str, context: str) -> int:
    """
    Deterministic hallucination check: returns 1 if the model's cited 'original_text'
    is genuinely grounded in the retrieved contract context (>= 55% content-word overlap
    or 40-char exact anchor), else 0 (fabricated/hallucinated quote).
    """
    norm_q = normalize(quote)
    norm_c = normalize(context)
    if not norm_q or len(norm_q) < 15 or norm_q in ("unknown", "none", "n a"):
        return 0
    if norm_q in norm_c:
        return 1
    if len(norm_q) > 40 and (norm_q[:40] in norm_c or norm_q[-40:] in norm_c):
        return 1
    q_tokens = [t for t in norm_q.split() if len(t) > 3]
    if not q_tokens:
        return 0
    c_set = set(norm_c.split())
    overlap = sum(1 for t in q_tokens if t in c_set) / len(q_tokens)
    return 1 if overlap >= 0.55 else 0


def matches_ground_truth(output_text: str, gt_spans: List[str]) -> int:
    """
    Returns 1 if the model's output (verdict + original_text) captures the
    lawyer-annotated CUAD ground-truth span (>= 40% key-token recall or 45-char anchor).
    """
    norm_out = normalize(output_text)
    if not norm_out:
        return 0
    out_set = set(norm_out.split())
    for span in gt_spans:
        norm_s = normalize(span)
        if not norm_s:
            continue
        if norm_s in norm_out:
            return 1
        if len(norm_s) > 45 and (norm_s[:45] in norm_out or norm_s[-45:] in norm_out):
            return 1
        s_tokens = [t for t in norm_s.split() if len(t) > 3]
        if len(s_tokens) >= 4:
            overlap = sum(1 for t in s_tokens if t in out_set) / len(s_tokens)
            if overlap >= 0.40:
                return 1
    return 0


def run_single_llm_baseline(query: str, context: str) -> Dict[str, Any]:
    """Mode 1 (Baseline): Single-prompt structured RAG without multi-agent decomposition or verifier."""
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a legal assistant. Answer the user's contract audit query based on the provided context. "
            "Output a structured JSON verdict matching the schema. Do not use markdown tables.\n\n"
            "Document Context:\n{context}",
        ),
        ("human", "{query}"),
    ])
    formatted = prompt.invoke({"context": context, "query": query})
    t0 = time.perf_counter()
    decision: JudgeDecision = llm_gateway.invoke_with_failover(
        formatted, schema=JudgeDecision, estimated_tokens=2500
    )
    latency_s = time.perf_counter() - t0
    return {
        "final_verdict": decision.final_verdict,
        "original_text": decision.original_text,
        "risk_level": decision.risk_level,
        "confidence_score": decision.confidence_score,
        "latency_s": round(latency_s, 2),
    }


def run_amalda_ablation_and_full(query: str, context: str) -> Dict[str, Any]:
    """
    Executes Mode 2 (AMALDA without Verifier: Clause -> Risk -> Judge) and
    continues directly into Mode 3 (AMALDA Full: + Verifier + Reflection + Trust Gate)
    so zero LLM calls are duplicated.
    """
    state: Dict[str, Any] = {
        "query": query,
        "thread_id": "scopus_eval",
        "retrieved_context": context,
        "conversation_history": [],
        "clause_analysis": "",
        "risk_analysis": "",
        "is_deep_dive": False,
        "verification_attempts": 0,
        "verification_critique": "",
    }

    t0 = time.perf_counter()
    state.update(clause_agent(state))
    state.update(risk_agent(state))
    state.update(judge_agent(state))
    no_verifier_latency_s = time.perf_counter() - t0

    # Snapshot Mode 2 (AMALDA without Verifier)
    mode2_snapshot = {
        "final_verdict": state.get("final_verdict", ""),
        "original_text": state.get("original_text", ""),
        "risk_level": state.get("risk_level", "UNKNOWN"),
        "confidence_score": state.get("confidence_score", 0),
        "latency_s": round(no_verifier_latency_s, 2),
    }

    # Continue into Mode 3 (Verifier -> Reflection Loop -> Trust Gate)
    while True:
        state.update(verifier_agent(state))
        route = should_rejudge(state)
        if route == "fail_rewrite":
            state.update(judge_agent(state))
        else:
            break

    state.update(trust_gate_node(state))
    full_latency_s = time.perf_counter() - t0

    verifier_triggered_rewrite = 1 if state.get("verification_attempts", 1) > 1 else 0
    trust_gate_flagged = 1 if state.get("verification_critique") == "ACCEPTED_WITH_WARNINGS_BY_TRUST_GATE" else 0

    mode3_snapshot = {
        "final_verdict": state.get("final_verdict", ""),
        "original_text": state.get("original_text", ""),
        "risk_level": state.get("risk_level", "UNKNOWN"),
        "confidence_score": state.get("confidence_score", 0),
        "verification_attempts": state.get("verification_attempts", 1),
        "verifier_triggered_rewrite": verifier_triggered_rewrite,
        "trust_gate_flagged": trust_gate_flagged,
        "latency_s": round(full_latency_s, 2),
    }

    return {"mode2": mode2_snapshot, "mode3": mode3_snapshot}


def load_checkpoints() -> Dict[int, Dict[str, Any]]:
    done: Dict[int, Dict[str, Any]] = {}
    if CHECKPOINT_PATH.exists():
        with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    rec = json.loads(line)
                    done[rec["index"]] = rec
    return done


def main():
    if not MANIFEST_PATH.exists():
        print(f"ERROR: Manifest not found at {MANIFEST_PATH}")
        return

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    vdb = VectorDatabase()
    completed = load_checkpoints()
    print(f"\n=== PHASE 3: Multi-Agent Ablation Study (N={len(manifest)}, Resuming: {len(completed)} done) ===")

    for item in manifest:
        idx = item["index"]
        if idx in completed:
            print(f"  [{idx:02d}/50] SKIP (checkpointed) - {item['filename']}")
            continue

        filename = item["filename"]
        query = item["query"]
        gt_spans = item.get("all_ground_truth_spans") or [item["ground_truth_span"]]

        # Retrieve Top-6 chunks from Supabase pgvector
        search_res = vdb.search(
            query=query,
            user_id=BENCHMARK_USER_ID,
            document_ids=[filename],
            n_results=TOP_K,
        )
        docs = search_res["documents"][0]
        ids = search_res["ids"][0]
        metas = search_res["metadatas"][0]
        context_str = "\n\n".join(
            f"[CHUNK {cid} | Page {m.get('page', 1)}]\n{txt}"
            for cid, m, txt in zip(ids, metas, docs)
        )

        print(f"  [{idx:02d}/50] Running 3-mode ablation: {item['category']} ({filename})")

        try:
            m1 = run_single_llm_baseline(query, context_str)
            time.sleep(2.0)
            m23 = run_amalda_ablation_and_full(query, context_str)
            m2 = m23["mode2"]
            m3 = m23["mode3"]
        except Exception as e:
            print(f"    [ERROR on contract {idx:02d}]: {e} — stopping cleanly so you can resume.")
            break

        record = {
            "index": idx,
            "filename": filename,
            "category": item["category"],
            # Mode 1: Single-LLM RAG Baseline
            "m1_grounded": is_quote_grounded(m1["original_text"], context_str),
            "m1_gt_recall": matches_ground_truth(m1["final_verdict"] + " " + m1["original_text"], gt_spans),
            "m1_confidence": m1["confidence_score"],
            "m1_latency_s": m1["latency_s"],
            # Mode 2: AMALDA (No Verifier)
            "m2_grounded": is_quote_grounded(m2["original_text"], context_str),
            "m2_gt_recall": matches_ground_truth(m2["final_verdict"] + " " + m2["original_text"], gt_spans),
            "m2_confidence": m2["confidence_score"],
            "m2_latency_s": m2["latency_s"],
            # Mode 3: AMALDA Full (+ Verifier + Trust Gate)
            "m3_grounded": is_quote_grounded(m3["original_text"], context_str),
            "m3_gt_recall": matches_ground_truth(m3["final_verdict"] + " " + m3["original_text"], gt_spans),
            "m3_confidence": m3["confidence_score"],
            "m3_attempts": m3["verification_attempts"],
            "m3_rewrite_triggered": m3["verifier_triggered_rewrite"],
            "m3_trust_gate_flagged": m3["trust_gate_flagged"],
            "m3_latency_s": m3["latency_s"],
        }

        with open(CHECKPOINT_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
        completed[idx] = record

        print(
            f"           M1(G={record['m1_grounded']}, GT={record['m1_gt_recall']}, {m1['latency_s']}s) | "
            f"M2(G={record['m2_grounded']}, GT={record['m2_gt_recall']}, {m2['latency_s']}s) | "
            f"M3(G={record['m3_grounded']}, GT={record['m3_gt_recall']}, att={m3['verification_attempts']}, {m3['latency_s']}s)"
        )
        time.sleep(CONTRACT_SLEEP_SEC)

    rows = [completed[k] for k in sorted(completed.keys())]
    if not rows:
        print("No completed rows to summarize yet.")
        return

    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    n = len(rows)
    summary = {
        "dataset": "CUAD v1 (Hendrycks et al., NeurIPS 2021)",
        "contracts_evaluated": n,
        "single_llm_rag_baseline": {
            "quote_groundedness": round(sum(r["m1_grounded"] for r in rows) / n, 4),
            "cuad_gt_recall": round(sum(r["m1_gt_recall"] for r in rows) / n, 4),
            "mean_confidence": round(sum(r["m1_confidence"] for r in rows) / n, 2),
            "mean_latency_s": round(sum(r["m1_latency_s"] for r in rows) / n, 2),
        },
        "amalda_no_verifier": {
            "quote_groundedness": round(sum(r["m2_grounded"] for r in rows) / n, 4),
            "cuad_gt_recall": round(sum(r["m2_gt_recall"] for r in rows) / n, 4),
            "mean_confidence": round(sum(r["m2_confidence"] for r in rows) / n, 2),
            "mean_latency_s": round(sum(r["m2_latency_s"] for r in rows) / n, 2),
        },
        "amalda_full_with_verifier_trust_gate": {
            "quote_groundedness": round(sum(r["m3_grounded"] for r in rows) / n, 4),
            "cuad_gt_recall": round(sum(r["m3_gt_recall"] for r in rows) / n, 4),
            "mean_confidence": round(sum(r["m3_confidence"] for r in rows) / n, 2),
            "mean_verification_attempts": round(sum(r["m3_attempts"] for r in rows) / n, 2),
            "self_correction_rate": round(sum(r["m3_rewrite_triggered"] for r in rows) / n, 4),
            "trust_gate_flag_rate": round(sum(r["m3_trust_gate_flagged"] for r in rows) / n, 4),
            "mean_latency_s": round(sum(r["m3_latency_s"] for r in rows) / n, 2),
        },
    }

    with open(SUMMARY_OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"\n================ PHASE 3 SCOPUS ABLATION SUMMARY (N={n}) ================")
    print(json.dumps(summary, indent=2))
    print(f"\nSaved CSV:     {CSV_OUT}")
    print(f"Saved Summary: {SUMMARY_OUT}")


if __name__ == "__main__":
    main()