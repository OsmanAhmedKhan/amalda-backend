import csv
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Any

import httpx
import numpy as np
from dotenv import load_dotenv
from rank_bm25 import BM25Okapi

# Ensure backend/ is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env", override=False)

from app.retrieval.vector_store import VectorDatabase

MANIFEST_PATH = Path(__file__).resolve().parent / "data" / "cuad_50_manifest.json"
RESULTS_DIR = Path(__file__).resolve().parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

CSV_OUT = RESULTS_DIR / "phase2_retrieval_results.csv"
SUMMARY_OUT = RESULTS_DIR / "phase2_retrieval_summary.json"

BENCHMARK_USER_ID = "scopus_eval_cuad50"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
EMBED_BATCH_SIZE = 20
BATCH_SLEEP_SEC = 3.5
QUERY_SLEEP_SEC = 1.5
TOP_K = 6
RRF_K = 60


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """Sliding-window character chunker matching AMALDA's ~1000-char chunk budget."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(text):
        chunk = text[start : start + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
        if start + chunk_size >= len(text):
            break
        start += step
    return chunks


def embed_with_backoff(vdb: VectorDatabase, texts: List[str], max_retries: int = 5) -> List[List[float]]:
    """Calls Gemini embedding API with exponential backoff on 429/5xx."""
    for attempt in range(max_retries):
        try:
            return vdb.embedding_fn.embed(texts)
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if status in (429, 500, 502, 503, 504):
                wait = 15 * (attempt + 1)
                print(f"    [Rate Limit / HTTP {status}] Sleeping {wait}s before retry {attempt + 1}/{max_retries}...")
                time.sleep(wait)
            else:
                raise
        except Exception as e:
            wait = 10 * (attempt + 1)
            print(f"    [Transient Error: {e}] Sleeping {wait}s before retry {attempt + 1}/{max_retries}...")
            time.sleep(wait)
    raise RuntimeError("Exceeded max retries for Gemini embedding API.")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", text.lower())).strip()


def is_ground_truth_hit(chunk_text_val: str, gt_spans: List[str]) -> bool:
    """
    Returns True if the retrieved chunk contains any lawyer-annotated ground-truth span
    (via exact normalized substring match or >= 50% token containment for spans split across boundaries).
    """
    norm_chunk = normalize(chunk_text_val)
    if not norm_chunk:
        return False
    chunk_tokens = set(norm_chunk.split())

    for span in gt_spans:
        norm_span = normalize(span)
        if not norm_span:
            continue
        # 1. Direct substring match (or 60-char core anchor)
        if norm_span in norm_chunk:
            return True
        if len(norm_span) > 60 and norm_span[:60] in norm_chunk:
            return True
        if len(norm_span) > 60 and norm_span[-60:] in norm_chunk:
            return True
        # 2. Token overlap >= 50% for long multi-sentence spans
        span_tokens = [t for t in norm_span.split() if len(t) > 3]
        if len(span_tokens) >= 5:
            overlap = sum(1 for t in span_tokens if t in chunk_tokens) / len(span_tokens)
            if overlap >= 0.50:
                return True
    return False


def index_manifest(vdb: VectorDatabase, manifest: List[Dict[str, Any]]) -> None:
    print(f"\n=== STEP 2A: Indexing {len(manifest)} CUAD Contracts into Supabase pgvector ===")
    insert_sql = """
        INSERT INTO document_chunks (id, user_id, filename, page_number, content, embedding)
        VALUES (%s, %s, %s, %s, %s, %s::extensions.vector)
        ON CONFLICT (id) DO UPDATE SET
            user_id = EXCLUDED.user_id,
            content = EXCLUDED.content,
            embedding = EXCLUDED.embedding
    """

    for item in manifest:
        idx = item["index"]
        filename = item["filename"]
        chunks = chunk_text(item["contract_text"])

        # Checkpoint: skip only if ALL chunks for this contract are already indexed
        existing = vdb.get_chunks_by_filename(filename=filename, user_id=BENCHMARK_USER_ID)
        if len(existing) >= len(chunks):
            print(f"  [{idx:02d}/50] SKIP (already indexed: {len(existing)}/{len(chunks)} chunks) - {filename}")
            continue

        print(f"  [{idx:02d}/50] Indexing {len(chunks)} chunks - {filename} ({item['category']})")

        with vdb._get_conn() as conn:
            with conn.cursor() as cur:
                for b_start in range(0, len(chunks), EMBED_BATCH_SIZE):
                    batch = chunks[b_start : b_start + EMBED_BATCH_SIZE]
                    embeddings = embed_with_backoff(vdb, batch)
                    for offset, (chunk_str, vec) in enumerate(zip(batch, embeddings)):
                        c_idx = b_start + offset
                        cid = f"{BENCHMARK_USER_ID}_{filename}_chunk_{c_idx}"
                        page_est = (c_idx // 3) + 1
                        vec_str = "[" + ",".join(str(x) for x in vec) + "]"
                        cur.execute(
                            insert_sql,
                            (cid, BENCHMARK_USER_ID, filename, page_est, chunk_str, vec_str),
                        )
                    conn.commit()
                    time.sleep(BATCH_SLEEP_SEC)

    print("✅ All 50 CUAD contracts are indexed in Supabase pgvector.\n")


def evaluate_retrieval(vdb: VectorDatabase, manifest: List[Dict[str, Any]]) -> None:
    print(f"=== STEP 2B: Benchmarking Dense-Only vs. Hybrid RRF (N={len(manifest)}) ===")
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

    for item in manifest:
        idx = item["index"]
        filename = item["filename"]
        query = item["query"]
        gt_spans = item.get("all_ground_truth_spans") or [item["ground_truth_span"]]

        # Embed query once
        query_vec = embed_with_backoff(vdb, [query])[0]
        vec_str = "[" + ",".join(str(x) for x in query_vec) + "]"

        # 1. Dense-only retrieval (pgvector cosine)
        t_dense_start = time.perf_counter()
        with vdb._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (vec_str, BENCHMARK_USER_ID, filename, pool_size))
                pool_rows = cur.fetchall()
        dense_latency_ms = (time.perf_counter() - t_dense_start) * 1000.0

        pool_ids = [r[0] for r in pool_rows]
        pool_docs = [r[1] for r in pool_rows]

        dense_top_k = pool_docs[:TOP_K]

        # 2. Hybrid RRF reranking (Dense + BM25Okapi, k=60)
        t_rrf_start = time.perf_counter()
        tokenized_pool = [doc.lower().split() for doc in pool_docs]
        bm25 = BM25Okapi(tokenized_pool)
        bm25_scores = bm25.get_scores(query.lower().split())

        dense_ranks = {doc_id: rank for rank, doc_id in enumerate(pool_ids)}
        sparse_sorted_indices = np.argsort(bm25_scores)[::-1]
        sparse_ranks = {pool_ids[i]: rank for rank, i in enumerate(sparse_sorted_indices)}

        hybrid_scores = {
            doc_id: (1.0 / (RRF_K + dense_ranks[doc_id])) + (1.0 / (RRF_K + sparse_ranks[doc_id]))
            for doc_id in pool_ids
        }
        sorted_ids = sorted(hybrid_scores, key=hybrid_scores.get, reverse=True)[:TOP_K]
        rrf_top_k = [pool_docs[pool_ids.index(doc_id)] for doc_id in sorted_ids]
        rrf_latency_ms = dense_latency_ms + ((time.perf_counter() - t_rrf_start) * 1000.0)

        def score_ranking(ranked_docs: List[str]):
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

        d_h1, d_h3, d_h6, d_rr = score_ranking(dense_top_k)
        r_h1, r_h3, r_h6, r_rr = score_ranking(rrf_top_k)

        rows_out.append({
            "index": idx,
            "filename": filename,
            "category": item["category"],
            "dense_hit1": d_h1,
            "dense_hit3": d_h3,
            "dense_hit6": d_h6,
            "dense_mrr": round(d_rr, 4),
            "dense_latency_ms": round(dense_latency_ms, 2),
            "rrf_hit1": r_h1,
            "rrf_hit3": r_h3,
            "rrf_hit6": r_h6,
            "rrf_mrr": round(r_rr, 4),
            "rrf_latency_ms": round(rrf_latency_ms, 2),
        })

        print(
            f"  [{idx:02d}/50] {item['category']:<27} | "
            f"Dense(H@1={d_h1}, MRR={d_rr:.2f}) vs RRF(H@1={r_h1}, MRR={r_rr:.2f})"
        )
        time.sleep(QUERY_SLEEP_SEC)

    # Write per-contract CSV
    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        writer.writeheader()
        writer.writerows(rows_out)

    # Aggregate Scopus summary metrics
    n = len(rows_out)
    summary = {
        "dataset": "CUAD v1 (Hendrycks et al., NeurIPS 2021)",
        "num_contracts": n,
        "embedding_model": "gemini-embedding-001 (768-dim)",
        "vector_store": "Supabase PostgreSQL pgvector",
        "rrf_k": RRF_K,
        "top_k": TOP_K,
        "dense_only": {
            "hit_at_1": round(sum(r["dense_hit1"] for r in rows_out) / n, 4),
            "hit_at_3": round(sum(r["dense_hit3"] for r in rows_out) / n, 4),
            "hit_at_6": round(sum(r["dense_hit6"] for r in rows_out) / n, 4),
            "mrr_at_6": round(sum(r["dense_mrr"] for r in rows_out) / n, 4),
            "mean_latency_ms": round(sum(r["dense_latency_ms"] for r in rows_out) / n, 2),
        },
        "hybrid_rrf": {
            "hit_at_1": round(sum(r["rrf_hit1"] for r in rows_out) / n, 4),
            "hit_at_3": round(sum(r["rrf_hit3"] for r in rows_out) / n, 4),
            "hit_at_6": round(sum(r["rrf_hit6"] for r in rows_out) / n, 4),
            "mrr_at_6": round(sum(r["rrf_mrr"] for r in rows_out) / n, 4),
            "mean_latency_ms": round(sum(r["rrf_latency_ms"] for r in rows_out) / n, 2),
        },
    }

    with open(SUMMARY_OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n================ PHASE 2 SCOPUS RETRIEVAL SUMMARY (N=50) ================")
    print(json.dumps(summary, indent=2))
    print(f"\nSaved CSV:     {CSV_OUT}")
    print(f"Saved Summary: {SUMMARY_OUT}")


def main():
    if not MANIFEST_PATH.exists():
        print(f"ERROR: Manifest not found at {MANIFEST_PATH}. Run prepare_cuad_50.py first.")
        return

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    vdb = VectorDatabase()
    index_manifest(vdb, manifest)
    evaluate_retrieval(vdb, manifest)


if __name__ == "__main__":
    main()