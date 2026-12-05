import os
import re
import time
import logging
import numpy as np
import httpx
import psycopg2
from typing import List, Dict, Any, Optional
from rank_bm25 import BM25Okapi
from app.core.config import settings

logger = logging.getLogger("AMALDA_API")

# English + legal-prompt boilerplate stop-words for clean BM25 tokenization
STOP_WORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "by",
    "at", "from", "as", "is", "are", "was", "were", "be", "been", "being",
    "this", "that", "these", "those", "it", "its", "not", "no", "nor", "but",
    "if", "then", "else", "when", "where", "which", "who", "whom", "whose",
    "what", "how", "any", "all", "each", "every", "such", "under", "into",
    "shall", "may", "will", "would", "should", "can", "could", "must",
    "analyze", "clause", "contract", "agreement", "quote", "exact", "relevant",
    "text", "explain", "legal", "risk", "provide", "safe", "revision", "please",
}


def _tokenize_clean(text: str) -> List[str]:
    """Regex alphanumeric tokenizer with stop-word filtering for BM25."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    filtered = [t for t in tokens if len(t) > 1 and t not in STOP_WORDS]
    return filtered if filtered else tokens


class GeminiHTTPEmbeddingFunction:
    """Lightweight HTTP wrapper for Gemini gemini-embedding-001 (768 dimensions) with rate-limit backoff."""
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-embedding-001:batchEmbedContents"
        )

    def embed(self, texts: List[str]) -> List[List[float]]:
        headers = {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json",
        }
        payload = {
            "requests": [
                {
                    "model": "models/gemini-embedding-001",
                    "content": {"parts": [{"text": text}]},
                    "outputDimensionality": 768,
                }
                for text in texts
            ]
        }

        max_retries = 6
        last_error: Optional[Exception] = None

        with httpx.Client(timeout=60.0) as client:
            for attempt in range(1, max_retries + 1):
                try:
                    response = client.post(self.url, headers=headers, json=payload)

                    if response.status_code in (429, 503):
                        retry_after_raw = response.headers.get("retry-after")
                        if retry_after_raw:
                            try:
                                wait_s = max(2.0, min(float(retry_after_raw), 65.0))
                            except ValueError:
                                wait_s = min(60.0, 5.0 * (2 ** (attempt - 1)))
                        else:
                            wait_s = min(60.0, 5.0 * (2 ** (attempt - 1)))

                        if attempt == max_retries:
                            response.raise_for_status()

                        logger.warning(
                            f"⚠️ Gemini embeddings hit {response.status_code} "
                            f"(attempt {attempt}/{max_retries}). Waiting {wait_s:.1f}s before retry..."
                        )
                        time.sleep(wait_s)
                        continue

                    response.raise_for_status()
                    data = response.json()
                    return [item["values"] for item in data["embeddings"]]

                except (httpx.TimeoutException, httpx.NetworkError) as exc:
                    last_error = exc
                    if attempt == max_retries:
                        raise
                    wait_s = min(30.0, 3.0 * attempt)
                    logger.warning(
                        f"⚠️ Gemini embeddings network error ({exc}) "
                        f"(attempt {attempt}/{max_retries}). Retrying in {wait_s:.1f}s..."
                    )
                    time.sleep(wait_s)

        if last_error:
            raise last_error
        raise RuntimeError("Gemini embedding failed after maximum retries.")


class VectorDatabase:
    """
    100% Persistent Multi-Tenant Cloud Vector Store powered by Supabase PostgreSQL + pgvector.
    Every vector chunk is strictly scoped by user_id.
    """
    def __init__(self):
        gemini_key = os.getenv("GEMINI_API_KEY") or settings.GEMINI_API_KEY
        if not gemini_key:
            raise ValueError("GEMINI_API_KEY is required for remote embeddings.")
        if not settings.DATABASE_URL:
            raise ValueError("DATABASE_URL is required for Supabase pgvector.")

        self.embedding_fn = GeminiHTTPEmbeddingFunction(api_key=gemini_key)
        self._init_vector_table()

    def _get_conn(self):
        return psycopg2.connect(settings.DATABASE_URL)

    def _init_vector_table(self):
        ddl = """
        CREATE TABLE IF NOT EXISTS document_chunks (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            filename TEXT NOT NULL,
            page_number INTEGER DEFAULT 1,
            content TEXT NOT NULL,
            embedding extensions.vector(768),
            created_at TIMESTAMPTZ DEFAULT NOW()
        );
        ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS user_id TEXT;
        CREATE INDEX IF NOT EXISTS idx_document_chunks_user_filename
            ON document_chunks (user_id, filename);
        """
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(ddl)
            conn.commit()
        logger.info("🟢 Initialized Supabase pgvector table: document_chunks (multi-tenant)")

    def count(self) -> int:
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM document_chunks")
                return cur.fetchone()[0]

    def get_chunks_by_filename(
        self, filename: str, user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        if user_id:
            query = """
                SELECT id, content, page_number, filename
                FROM document_chunks
                WHERE user_id = %s AND filename = %s
                ORDER BY page_number ASC
            """
            params = (user_id, filename)
        else:
            query = """
                SELECT id, content, page_number, filename
                FROM document_chunks
                WHERE filename = %s
                ORDER BY page_number ASC
            """
            params = (filename,)

        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                rows = cur.fetchall()
        return [
            {
                "node_id": r[0],
                "text": r[1],
                "metadata": {"page_number": r[2], "page": r[2], "filename": r[3]},
            }
            for r in rows
        ]

    def index_document(self, parsed_doc, user_id: Optional[str] = None) -> None:
        ids, documents, page_nums = [], [], []
        prefix = f"{user_id}_" if user_id else ""

        for idx, node in enumerate(parsed_doc.nodes):
            raw_id = getattr(node, "node_id", f"{parsed_doc.filename}_chunk_{idx}")
            ids.append(f"{prefix}{raw_id}")
            documents.append(node.text)

            page_num = 1
            if hasattr(node, "bounding_box") and hasattr(node.bounding_box, "page_number"):
                page_num = node.bounding_box.page_number
            elif hasattr(node, "page_number"):
                page_num = node.page_number
            elif hasattr(node, "metadata") and isinstance(node.metadata, dict):
                page_num = node.metadata.get("page_number", node.metadata.get("page", 1))
            page_nums.append(int(page_num))

        batch_size = 40
        insert_sql = """
            INSERT INTO document_chunks (id, user_id, filename, page_number, content, embedding)
            VALUES (%s, %s, %s, %s, %s, %s::extensions.vector)
            ON CONFLICT (id) DO UPDATE SET
                user_id = EXCLUDED.user_id,
                content = EXCLUDED.content,
                embedding = EXCLUDED.embedding
        """
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                for batch_idx, i in enumerate(range(0, len(ids), batch_size)):
                    if batch_idx > 0:
                        # Pace multi-batch embedding calls to stay under Gemini RPM/TPM burst limits
                        time.sleep(1.5)

                    batch_docs = documents[i:i + batch_size]
                    embeddings = self.embedding_fn.embed(batch_docs)
                    for cid, pnum, text_val, vec in zip(
                        ids[i:i + batch_size],
                        page_nums[i:i + batch_size],
                        batch_docs,
                        embeddings,
                    ):
                        vec_str = "[" + ",".join(str(x) for x in vec) + "]"
                        cur.execute(
                            insert_sql,
                            (cid, user_id, parsed_doc.filename, pnum, text_val, vec_str),
                        )
            conn.commit()

    def delete_document_embeddings(
        self, filename: str, user_id: Optional[str] = None
    ) -> int:
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                if user_id:
                    cur.execute(
                        "DELETE FROM document_chunks WHERE user_id = %s AND filename = %s",
                        (user_id, filename),
                    )
                else:
                    cur.execute(
                        "DELETE FROM document_chunks WHERE filename = %s",
                        (filename,),
                    )
                deleted = cur.rowcount
            conn.commit()
        return deleted

    def delete_user_embeddings(self, user_id: str) -> int:
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM document_chunks WHERE user_id = %s",
                    (user_id,),
                )
                deleted = cur.rowcount
            conn.commit()
        return deleted

    def search(
        self,
        query: str,
        user_id: Optional[str] = None,
        document_ids: List[str] = None,
        n_results: int = 10,
        lambda_mult: float = 0.5,
    ) -> Dict[str, Any]:
        pool_size = max(20, n_results * 3)
        query_vec = self.embedding_fn.embed([query])[0]
        vec_str = "[" + ",".join(str(x) for x in query_vec) + "]"

        conditions = []
        params: List[Any] = [vec_str]

        if user_id:
            conditions.append("user_id = %s")
            params.append(user_id)
        if document_ids and len(document_ids) > 0:
            conditions.append("filename = ANY(%s)")
            params.append(document_ids)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(pool_size)

        sql = f"""
            SELECT id, content, filename, page_number,
                   (embedding OPERATOR(extensions.<=>) %s::extensions.vector) AS distance
            FROM document_chunks
            {where_clause}
            ORDER BY distance ASC
            LIMIT %s
        """

        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, tuple(params))
                rows = cur.fetchall()

        if not rows:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        pool_ids = [r[0] for r in rows]
        pool_docs = [r[1] for r in rows]
        pool_metas = [{"filename": r[2], "page": r[3], "page_number": r[3]} for r in rows]
        pool_dists = [float(r[4]) for r in rows]

        # Weighted Clean Hybrid RRF (80% Dense pgvector + 20% Stop-Word-Filtered BM25, k=60)
        tokenized_pool = [_tokenize_clean(doc) for doc in pool_docs]
        bm25 = BM25Okapi(tokenized_pool)
        bm25_scores = bm25.get_scores(_tokenize_clean(query))

        dense_ranks = {doc_id: rank for rank, doc_id in enumerate(pool_ids)}
        sparse_sorted_indices = np.argsort(bm25_scores)[::-1]
        sparse_ranks = {pool_ids[idx]: rank for rank, idx in enumerate(sparse_sorted_indices)}

        rrf_k = 60
        w_dense, w_sparse = 0.80, 0.20
        hybrid_scores = {
            doc_id: (w_dense / (rrf_k + dense_ranks[doc_id])) + (w_sparse / (rrf_k + sparse_ranks[doc_id]))
            for doc_id in pool_ids
        }
        sorted_ids = sorted(hybrid_scores, key=hybrid_scores.get, reverse=True)[:n_results]

        final_docs, final_metas, final_dists = [], [], []
        for doc_id in sorted_ids:
            idx = pool_ids.index(doc_id)
            final_docs.append(pool_docs[idx])
            final_metas.append(pool_metas[idx])
            final_dists.append(pool_dists[idx])

        return {
            "ids": [sorted_ids],
            "documents": [final_docs],
            "metadatas": [final_metas],
            "distances": [final_dists],
        }