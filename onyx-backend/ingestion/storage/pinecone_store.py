"""
Store enriched chunks into Pinecone (primary) with local JSON fallback.
Each project gets its own namespace: project-{project_id}

Local storage is used as a fast cache and offline fallback.
Files are saved under LOCAL_STORAGE_DIR/{project_id}/

Metadata stored per vector:
- source:       original file path or URL
- type:         pdf | docx | web_link | github_code | github_doc | github_notebook
- project_id:   for filtering at query time
- chunk_index:  position within the source document
- domain:       for web links
- path:         for GitHub files
"""

import hashlib
import json
import os
from typing import List, Tuple
from pathlib import Path

from pinecone import Pinecone
from langchain_openai import OpenAIEmbeddings
from config import PINECONE_API_KEY, PINECONE_INDEX_NAME, LOCAL_STORAGE_DIR

_pc     = None
_index  = None
_embed  = None

def _get_pinecone():
    global _pc, _index
    if _index is None:
        _pc    = Pinecone(api_key=PINECONE_API_KEY)
        _index = _pc.Index(PINECONE_INDEX_NAME)
    return _index

def _get_embedder():
    global _embed
    if _embed is None:
        _embed = OpenAIEmbeddings(model="text-embedding-3-large")
    return _embed

def _local_storage_path(project_id: str) -> Path:
    """Return the local storage directory for this project, creating it if needed."""
    path = Path(LOCAL_STORAGE_DIR) / project_id
    path.mkdir(parents=True, exist_ok=True)
    return path

def store_chunks(enriched_chunks: List[dict], project_id: str) -> Tuple[int, List[str]]:
    """
    Embed and upsert chunks into Pinecone under project namespace.
    Also saves a local JSON copy for fast retrieval / debugging.

    enriched_chunks: list of {
        "content":  str,   # final string to embed (from ai_summarizer)
        "original": dict,  # raw chunk dict with text/tables/images/metadata
    }

    Returns (number_of_vectors_upserted, list_of_chunk_ids).
    """
    if not enriched_chunks:
        return 0, []

    embedder  = _get_embedder()
    namespace = f"project-{project_id}"
    storage   = _local_storage_path(project_id)
    contents = [c["content"] for c in enriched_chunks]
    print("INFO: " + f"Embedding {len(contents)} chunks for project {project_id}")
    embeddings = embedder.embed_documents(contents)
    vectors    = []
    local_docs = []
    chunk_ids  = []

    for i, (chunk, embedding) in enumerate(zip(enriched_chunks, embeddings)):
        meta = chunk["original"]["metadata"].copy()
        meta.update({
            "project_id":  project_id,
            "chunk_index": i,
            "text":        chunk["content"][:1000],  # Pinecone metadata 40KB limit
            "original_text":   chunk["original"]["text"][:500],
            "has_tables":      bool(chunk["original"].get("tables")),
            "has_images":      bool(chunk["original"].get("images")),
            "tables_json":     json.dumps(chunk["original"].get("tables", [])),
            "images_count":    len(chunk["original"].get("images", [])),
        })
        chunk_id = hashlib.md5(
            f"{project_id}-{meta['source']}-{i}".encode()
        ).hexdigest()

        chunk_ids.append(chunk_id)
        vectors.append({
            "id":       chunk_id,
            "values":   embedding,
            "metadata": meta
        })
        local_docs.append({
            "id":        chunk_id,
            "content":   chunk["content"],
            "embedding": embedding,
            "metadata":  meta
        })
    try:
        index = _get_pinecone()
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            index.upsert(vectors=batch, namespace=namespace)
            print("INFO: " + f"Upserted batch {i//batch_size + 1} ({len(batch)} vectors) → {namespace}")
        print("INFO: " + f"Stored {len(vectors)} vectors in Pinecone namespace {namespace}")
    except Exception as e:
        print("WARNING: " + f"Pinecone upsert failed ({e}), falling back to local only")
    local_file = storage / "chunks.jsonl"
    with open(local_file, "a", encoding="utf-8") as f:
        for doc in local_docs:
            doc_slim = {k: v for k, v in doc.items() if k != "embedding"}
            f.write(json.dumps(doc_slim) + "\n")
    print("INFO: " + f"Appended {len(local_docs)} chunks to {local_file}")
    emb_file = storage / "embeddings.jsonl"
    with open(emb_file, "a", encoding="utf-8") as f:
        for doc in local_docs:
            f.write(json.dumps({"id": doc["id"], "embedding": doc["embedding"]}) + "\n")

    return len(vectors), chunk_ids

def delete_chunks(chunk_ids: List[str], project_id: str) -> None:
    """Delete specific vectors from Pinecone by ID."""
    if not chunk_ids:
        return
    namespace = f"project-{project_id}"
    try:
        index = _get_pinecone()
        batch_size = 1000
        for i in range(0, len(chunk_ids), batch_size):
            batch = chunk_ids[i:i + batch_size]
            index.delete(ids=batch, namespace=namespace)
            print("INFO: " + f"Deleted {len(batch)} vectors from {namespace}")
    except Exception as e:
        print("ERROR: " + f"Pinecone delete failed: {e}")
        raise

def delete_namespace(project_id: str) -> None:
    """Delete the entire Pinecone namespace for a project."""
    namespace = f"project-{project_id}"
    try:
        index = _get_pinecone()
        index.delete(delete_all=True, namespace=namespace)
        print("INFO: " + f"Deleted entire Pinecone namespace: {namespace}")
    except Exception as e:
        print("ERROR: " + f"Pinecone namespace delete failed: {e}")
        raise

def load_local_chunks(project_id: str) -> List[dict]:
    """Load all locally stored chunks for a project."""
    storage = _local_storage_path(project_id)
    local_file = storage / "chunks.jsonl"
    if not local_file.exists():
        return []

    docs = []
    with open(local_file, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                docs.append(json.loads(line))
    return docs

def load_local_embeddings(project_id: str) -> dict:
    """Return {id → embedding} for local similarity search."""
    storage = _local_storage_path(project_id)
    emb_file = storage / "embeddings.jsonl"
    if not emb_file.exists():
        return {}

    result = {}
    with open(emb_file, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                obj = json.loads(line)
                result[obj["id"]] = obj["embedding"]
    return result
