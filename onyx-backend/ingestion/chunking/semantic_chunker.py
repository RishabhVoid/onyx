"""
Title-aware semantic chunker for structured documents.
Wraps unstructured's chunk_by_title with FIRE config defaults.
Can be used standalone when you already have unstructured elements.
"""

from typing import List

from config import CHUNK_MAX_CHARS, CHUNK_NEW_AFTER, CHUNK_COMBINE_UNDER

def semantic_chunk(elements: list) -> list:
    """
    Chunk a list of unstructured elements by title structure.
    Returns chunked element objects.
    """
    from unstructured.chunking.title import chunk_by_title

    chunks = chunk_by_title(
        elements,
        max_characters=CHUNK_MAX_CHARS,
        new_after_n_chars=CHUNK_NEW_AFTER,
        combine_text_under_n_chars=CHUNK_COMBINE_UNDER
    )
    print(f"INFO: Semantic chunker: {len(elements)} -> {len(chunks)} chunk(s)")
    return chunks

def sliding_window_chunk(
    text: str,
    source: str,
    doc_type: str,
    chunk_size: int = 2000,
    overlap: int = 200,
    extra_meta: dict = None
) -> List[dict]:
    """
    General-purpose sliding window chunker for raw text.
    Splits on paragraph boundaries where possible.

    Returns list of chunk dicts ready for enrichment.
    """
    paragraphs = text.split("\n\n")
    chunks = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) < chunk_size:
            current += para + "\n\n"
        else:
            if current.strip():
                meta = {"source": source, "type": doc_type}
                if extra_meta:
                    meta.update(extra_meta)
                chunks.append({
                    "text":     current.strip(),
                    "tables":   [],
                    "images":   [],
                    "metadata": meta
                })
            current = current[-overlap:] + para + "\n\n"

    if current.strip():
        meta = {"source": source, "type": doc_type}
        if extra_meta:
            meta.update(extra_meta)
        chunks.append({
            "text":     current.strip(),
            "tables":   [],
            "images":   [],
            "metadata": meta
        })

    return chunks
