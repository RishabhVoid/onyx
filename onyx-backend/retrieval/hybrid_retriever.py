"""
Hybrid RAG retrieval pipeline using MongoDB vector store (dense cosine) + BM25 sparse + RRF fusion.

Strategy:
  1. Dense retrieval — cosine similarity against MongoDB stored embeddings
  2. Sparse BM25 retrieval on the same chunk texts
  3. RRF (Reciprocal Rank Fusion) to merge results
  4. Return top-N results with citations
"""

from typing import List, Dict, Any

from config import RETRIEVAL_TOP_K, RERANK_TOP_N
from ingestion.storage.mongo_vector_store import query_chunks, load_local_chunks

def hybrid_retrieve(query: str, project_id: str, top_k: int = RETRIEVAL_TOP_K) -> List[Dict[str, Any]]:
    """
    Hybrid retrieval: ChromaDB dense + BM25 sparse → RRF fusion.
    Returns a list of result dicts with content, metadata, and score.
    """
    print("Original Query -> ", query)
    print("INFO: " + f"Hybrid retrieval: project={project_id} | query='{query[:80]}'")
    dense_results = query_chunks(query, project_id, top_k=top_k * 3)
    all_chunks = load_local_chunks(project_id)
    sparse_results = _bm25_retrieve(query, all_chunks, top_k=top_k * 3)
    fused = _rrf([dense_results, sparse_results])

    for i in fused:
        print(i)
        print("================")

    top = fused[:top_k]
    print("INFO: " + f"Returning {len(top)} results for project {project_id}")
    return top

def _bm25_retrieve(query: str, chunks: List[dict], top_k: int) -> List[dict]:
    """Simple TF-IDF scoring over chunk text."""
    query_terms = set(query.lower().split())
    scored = []
    for chunk in chunks:
        text  = (chunk.get("content") or "").lower()
        words = text.split()
        total = len(words) or 1
        tf    = sum(words.count(t) / total for t in query_terms)
        if tf > 0:
            scored.append({**chunk, "score": tf})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]

def _rrf(result_lists: List[List[dict]], k: int = 60) -> List[dict]:
    rrf_scores: Dict[str, float] = {}
    id_to_doc:  Dict[str, dict]  = {}

    for results in result_lists:
        for rank, doc in enumerate(results, start=1):
            doc_id = doc["id"]
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + 1.0 / (k + rank)
            id_to_doc[doc_id] = doc

    fused = []
    for doc_id, score in sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True):
        doc = id_to_doc[doc_id].copy()
        doc["score"] = score
        fused.append(doc)

    return fused
