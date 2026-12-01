import csv
import json
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Any

import httpx
import numpy as np
from dotenv import load_dotenv
from rank_bm25 import BM25Okapi

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env", override=False)

from app.retrieval.vector_store import VectorDatabase

MANIFEST_PATH = Path(__file__).resolve().parent / "data" / "cuad_50_manifest.json"
RESULTS_DIR = Path(__file__).resolve().parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

CSV_OUT = RESULTS_DIR / "phase2b2_weighted_rrf_results.csv"
SUMMARY_OUT = RESULTS_DIR / "phase2b2_weighted_rrf_summary.json"

BENCHMARK_USER_ID = "scopus_eval_cuad50"
QUERY_SLEEP_SEC = 1.5
TOP_K = 6
RRF_K = 60

# Standard English + legal-prompt boilerplate stop-words
STOP_WORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "by",
    "at", "from", "as", "is", "are", "was", "were", "be", "been", "being",
    "this", "that", "these", "those", "it", "its", "not", "no", "nor", "but",
    "if", "then", "else", "when", "where", "which", "who", "whom", "whose",
    "what", "how", "any", "all", "each", "every", "such", "under", "into",
    "shall", "may", "will", "would", "should", "can", "could", "must",
    # Prompt instruction boilerplate
    "analyze", "clause", "contract", "agreement", "quote", "exact", "relevant",
    "text", "explain", "legal", "risk", "provide", "safe", "revision", "please",
}


def tokenize_clean(text: str) -> List[str]:
    """Regex alphanumeric tokenizer with stop-word filtering for BM25."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    filtered = [t for t in tokens if len(t) > 1 and t not in STOP_WORDS]
    return filtered if filtered else tokens


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", text.lower())).strip()


def is_ground_truth_hit(chunk_text_val: str, gt_spans: List[str]) -> bool:
    norm_chunk = normalize(chunk_text_val)
    if not norm_chunk:
        return False
    chunk_tokens = set(norm_chunk.split())

    for span in gt_spans:
        norm_span = normalize(span)
        if not norm_span:
            continue
        if norm_span in norm_chunk:
            return True
        if len(norm_span) > 60 and norm_span[:60] in norm_chunk:
            return True
        if len(norm_span) > 60 and norm_span[-60:] in norm_chunk:
            return True
        span_tokens = [t for t in norm_span.split() if len(t) > 3]
        if len(span_tokens) >= 5:
            overlap = sum(1 for t in span_tokens if t in chunk_tokens) / len(span_tokens)
            if overlap >= 0.50:
                return True
    return False


def score_ranking(ranked_docs: List[str], gt_spans: List[str]):
    first_hit_rank = None
    for r_idx, doc_text in enumerate(ranked_docs, start=1):
        if is_ground_truth_hit(doc_text, gt_spans):
            first_hit_rank = r_idx
            break
    hit1 = 1 if first_hit_rank == 1 else 0
    hit3 = 1 if (first_hit_rank is not None and first_hit_rank <= 3) else 0
    hit6 = 1 if (first_hit_rank is not None and first_hit_rank <= 6) else 0
    rr = (1.0 / first_hit_rank) if first_hit_rank is not None else 0.0
    return hit1, hit3, hit6, rr


def embed_with_backoff(vdb: VectorDatabase, texts: List[str], max_retries: int = 5) -> List[List[float]]:
    for attempt in range(max_retries):
        try:
            return vdb.embedding_fn.embed(texts)
        except httpx.HTTPStatusError as e:
            if e.response.status_code in (429, 500, 502, 503, 504):
                wait = 15 * (attempt + 1)
                print(f"    [Rate Limit / HTTP {e.response.status_code}] Sleeping {wait}s...")
                time.sleep(wait)
            else:
                raise
        except Exception as e:
            wait = 10 * (attempt + 1)
            print(f"    [Transient Error: {e}] Sleeping {wait}s...")
            time.sleep(wait)
    raise RuntimeError("Exceeded max retries for Gemini embedding API.")


def rrf_rank(
    pool_ids: List[str],
    pool_docs: List[str],
    sparse_ranks: Dict[str, int],
    w_dense: float,
    w_sparse: float,
) -> List[str]:
    dense_ranks = {doc_id: rank for rank, doc_id in enumerate(pool_ids)}
    scores = {
        doc_id: (w_dense / (RRF_K + dense_ranks[doc_id])) + (w_sparse / (RRF_K + sparse_ranks[doc_id]))
        for doc_id in pool_ids
    }
    sorted_ids = sorted(scores, key=scores.get, reverse=True)[:TOP_K]
    return [pool_docs[pool_ids.index(doc_id)] for doc_id in sorted_ids]


def main():
    if not MANIFEST_PATH.exists():
        print(f"ERROR: Manifest not found at {MANIFEST_PATH}")
        return

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    vdb = VectorDatabase()
    pool_size = max(20, TOP_K * 3)
    rows_out = []

    sql = """
        SELECT id, content, filename, page_number,
               (embedding OPERATOR(extensions.<=>) %s::extensions.vector) AS distance
        FROM document_chunks
        WHERE user_id = %s AND filename = %s
        ORDER BY distance ASC
        LIMIT %s
    """

    print(f"\n=== PHASE 2B-2: Retrieval Ablation (Dense vs Naive RRF vs Weighted Clean RRF, N={len(manifest)}) ===")

    for item in manifest:
        idx = item["index"]
        filename = item["filename"]
        query = item["query"]
        gt_spans = item.get("all_ground_truth_spans") or [item["ground_truth_span"]]

        query_vec = embed_with_backoff(vdb, [query])[0]
        vec_str = "[" + ",".join(str(x) for x in query_vec) + "]"

        t_dense_start = time.perf_counter()
        with vdb._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (vec_str, BENCHMARK_USER_ID, filename, pool_size))
                pool_rows = cur.fetchall()
        dense_ms = (time.perf_counter() - t_dense_start) * 1000.0

        pool_ids = [r[0] for r in pool_rows]
        pool_docs = [r[1] for r in pool_rows]

        # 1. Dense-only
        dense_top_k = pool_docs[:TOP_K]
        d_h1, d_h3, d_h6, d_rr = score_ranking(dense_top_k, gt_spans)

        # 2. Naive BM25 (raw .split(), 50/50)
        naive_bm25 = BM25Okapi([doc.lower().split() for doc in pool_docs])
        naive_scores = naive_bm25.get_scores(query.lower().split())
        naive_sparse_ranks = {pool_ids[i]: r for r, i in enumerate(np.argsort(naive_scores)[::-1])}
        naive_top_k = rrf_rank(pool_ids, pool_docs, naive_sparse_ranks, 0.50, 0.50)
        n_h1, n_h3, n_h6, n_rr = score_ranking(naive_top_k, gt_spans)

        # 3 & 4. Clean BM25 (regex + stop-word filtering) with 75/25 and 80/20 weights
        t_clean_start = time.perf_counter()
        clean_bm25 = BM25Okapi([tokenize_clean(doc) for doc in pool_docs])
        clean_scores = clean_bm25.get_scores(tokenize_clean(query))
        clean_sparse_ranks = {pool_ids[i]: r for r, i in enumerate(np.argsort(clean_scores)[::-1])}

        w75_top_k = rrf_rank(pool_ids, pool_docs, clean_sparse_ranks, 0.75, 0.25)
        clean_ms = dense_ms + ((time.perf_counter() - t_clean_start) * 1000.0)
        w75_h1, w75_h3, w75_h6, w75_rr = score_ranking(w75_top_k, gt_spans)

        w80_top_k = rrf_rank(pool_ids, pool_docs, clean_sparse_ranks, 0.80, 0.20)
        w80_h1, w80_h3, w80_h6, w80_rr = score_ranking(w80_top_k, gt_spans)

        rows_out.append({
            "index": idx,
            "filename": filename,
            "category": item["category"],
            "dense_h1": d_h1, "dense_h3": d_h3, "dense_h6": d_h6, "dense_mrr": round(d_rr, 4),
            "naive_rrf_h1": n_h1, "naive_rrf_h3": n_h3, "naive_rrf_h6": n_h6, "naive_rrf_mrr": round(n_rr, 4),
            "w75_rrf_h1": w75_h1, "w75_rrf_h3": w75_h3, "w75_rrf_h6": w75_h6, "w75_rrf_mrr": round(w75_rr, 4),
            "w80_rrf_h1": w80_h1, "w80_rrf_h3": w80_h3, "w80_rrf_h6": w80_h6, "w80_rrf_mrr": round(w80_rr, 4),
            "dense_ms": round(dense_ms, 2),
            "clean_rrf_ms": round(clean_ms, 2),
        })

        print(
            f"  [{idx:02d}/50] {item['category']:<27} | "
            f"Dense={d_rr:.2f} | NaiveRRF={n_rr:.2f} | W75={w75_rr:.2f} | W80={w80_rr:.2f}"
        )
        time.sleep(QUERY_SLEEP_SEC)

    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        writer.writeheader()
        writer.writerows(rows_out)

    n = len(rows_out)

    def agg(prefix: str):
        return {
            "hit_at_1": round(sum(r[f"{prefix}_h1"] for r in rows_out) / n, 4),
            "hit_at_3": round(sum(r[f"{prefix}_h3"] for r in rows_out) / n, 4),
            "hit_at_6": round(sum(r[f"{prefix}_h6"] for r in rows_out) / n, 4),
            "mrr_at_6": round(sum(r[f"{prefix}_mrr"] for r in rows_out) / n, 4),
        }

    summary = {
        "dataset": "CUAD v1 (Hendrycks et al., NeurIPS 2021)",
        "num_contracts": n,
        "dense_only": {**agg("dense"), "mean_latency_ms": round(sum(r["dense_ms"] for r in rows_out) / n, 2)},
        "naive_rrf_50_50": agg("naive_rrf"),
        "weighted_clean_rrf_75_25": {**agg("w75_rrf"), "mean_latency_ms": round(sum(r["clean_rrf_ms"] for r in rows_out) / n, 2)},
        "weighted_clean_rrf_80_20": agg("w80_rrf"),
    }

    with open(SUMMARY_OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n================ PHASE 2B-2 RETRIEVAL ABLATION SUMMARY (N=50) ================")
    print(json.dumps(summary, indent=2))
    print(f"\nSaved CSV:     {CSV_OUT}")
    print(f"Saved Summary: {SUMMARY_OUT}")


if __name__ == "__main__":
    main()