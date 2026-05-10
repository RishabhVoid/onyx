"""
MongoDB Vector Store — replaces ChromaDB.

Chunks are stored in the `chunks` collection as:
  {
    chunk_id:   str   (md5 hash for deduplication),
    project_id: str,
    content:    str   (text shown to LLM in citations),
    embedding:  list[float]  (OpenAI text-embedding-3-small, dim=1536),
    metadata:   dict  (source, type, domain, section_title, etc.)
  }

Vector search is cosine similarity computed in Python with numpy after
fetching all chunk embeddings for the project. This is fast for typical
project sizes (<50k chunks) and requires no special MongoDB Atlas tier.
"""

import hashlib
from typing import List, Tuple, Optional

import numpy as np
from pymongo import UpdateOne

from config import OPENAI_API_KEY, EMBEDDING_MODEL
from db.mongo import _chunks, _clean

_embed_client = None

def _get_openai():
    global _embed_client
    if _embed_client is None:
        from openai import OpenAI
        _embed_client = OpenAI(api_key=OPENAI_API_KEY)
    return _embed_client

def _embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed a batch of texts. Returns list of embedding vectors."""
    client = _get_openai()
    batch_size = 256
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        resp = client.embeddings.create(input=batch, model=EMBEDDING_MODEL)
        all_embeddings.extend([r.embedding for r in resp.data])
    return all_embeddings

def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two 1-D vectors."""
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))

def store_chunks(enriched_chunks: List[dict], project_id: str) -> Tuple[int, List[str]]:
    """
    Embed and store chunks in MongoDB.
    Returns (count_stored, chunk_ids).
    """
    if not enriched_chunks:
        return 0, []

    contents  = [c["content"] for c in enriched_chunks]
    print(f"INFO: Embedding {len(contents)} chunks for project {project_id}...")
    embeddings = _embed_texts(contents)

    chunk_ids = []
    ops = []

    for i, (chunk, embedding) in enumerate(zip(enriched_chunks, embeddings)):
        content   = chunk["content"]
        meta_raw  = chunk["original"]["metadata"].copy()

        meta = {
            "source":     str(meta_raw.get("source", "")),
            "type":       str(meta_raw.get("type", "unknown")),
            "project_id": project_id,
        }
        for field in ("domain", "section_title", "section_path", "page_title",
                      "language", "has_explanation", "path"):
            if field in meta_raw:
                meta[field] = str(meta_raw[field])

        chunk_id = hashlib.md5(
            f"{project_id}-{meta['source']}-{i}".encode()
        ).hexdigest()

        chunk_ids.append(chunk_id)
        ops.append(UpdateOne(
            {"chunk_id": chunk_id},
            {"$set": {
                "chunk_id":   chunk_id,
                "project_id": project_id,
                "content":    content,
                "embedding":  embedding,
                "metadata":   meta,
            }},
            upsert=True,
        ))
    batch_size = 500
    col = _chunks()
    for i in range(0, len(ops), batch_size):
        result = col.bulk_write(ops[i:i + batch_size], ordered=False)
        print(f"INFO: Upserted batch {i // batch_size + 1} "
              f"({result.upserted_count} new, {result.modified_count} updated)")

    print(f"INFO: Stored {len(chunk_ids)} chunks in MongoDB for project {project_id}")
    return len(chunk_ids), chunk_ids

def query_chunks(query: str, project_id: str, top_k: int = 5) -> List[dict]:
    """
    Embed the query then compute cosine similarity against all stored
    embeddings for this project. Returns top_k results.
    """
    col = _chunks()
    count = col.count_documents({"project_id": project_id})
    if count == 0:
        return []
    cursor = col.find(
        {"project_id": project_id},
        {"_id": 0, "chunk_id": 1, "content": 1, "metadata": 1, "embedding": 1}
    )
    docs = list(cursor)

    if not docs:
        return []
    query_vec = np.array(_embed_texts([query])[0], dtype=np.float32)
    scores = []
    for doc in docs:
        emb = doc.get("embedding")
        if not emb:
            continue
        sim = _cosine_similarity(query_vec, np.array(emb, dtype=np.float32))
        scores.append((sim, doc))
    scores.sort(key=lambda x: x[0], reverse=True)
    top = scores[:top_k]

    return [
        {
            "id":       doc["chunk_id"],
            "content":  doc["content"],
            "metadata": doc.get("metadata", {}),
            "score":    float(sim),
        }
        for sim, doc in top
    ]

def load_local_chunks(project_id: str) -> List[dict]:
    """
    Load all chunk text + metadata for BM25 sparse retrieval.
    Excludes embedding array to keep memory low.
    """
    col = _chunks()
    cursor = col.find(
        {"project_id": project_id},
        {"_id": 0, "chunk_id": 1, "content": 1, "metadata": 1}
    )
    return [
        {"id": doc["chunk_id"], "content": doc["content"], "metadata": doc.get("metadata", {})}
        for doc in cursor
    ]

def delete_chunks(chunk_ids: List[str], project_id: str) -> None:
    if not chunk_ids:
        return
    result = _chunks().delete_many({"chunk_id": {"$in": chunk_ids}, "project_id": project_id})
    print(f"INFO: Deleted {result.deleted_count} chunks from project {project_id}")

def delete_namespace(project_id: str) -> None:
    """Delete ALL chunks for a project."""
    result = _chunks().delete_many({"project_id": project_id})
    print(f"INFO: Deleted {result.deleted_count} chunks for project {project_id}")
