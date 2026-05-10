"""
Plain text / Markdown ingestion handler.
Fast and simple — just read and chunk.
"""

from typing import List
from pathlib import Path

from config import CHUNK_MAX_CHARS

def ingest_text(file_path: str) -> List[dict]:
    """
    Ingest a .txt or .md file.
    Returns list of raw chunk dicts.
    """
    print(f"INFO: Ingesting text file: {file_path}")
    text = Path(file_path).read_text(encoding="utf-8", errors="ignore")
    doc_type = "markdown" if file_path.lower().endswith(".md") else "text"
    chunks = _chunk_text(text, source=file_path, doc_type=doc_type)
    print(f"INFO: Text file produced {len(chunks)} chunks from {Path(file_path).name}")
    return chunks

def _chunk_text(text: str, source: str, doc_type: str) -> List[dict]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks  = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= CHUNK_MAX_CHARS:
            current = (current + "\n\n" + para).strip()
        else:
            if current:
                chunks.append(_make_chunk(current, source, doc_type))
            while len(para) > CHUNK_MAX_CHARS:
                chunks.append(_make_chunk(para[:CHUNK_MAX_CHARS], source, doc_type))
                para = para[CHUNK_MAX_CHARS:]
            current = para

    if current:
        chunks.append(_make_chunk(current, source, doc_type))

    return chunks

def _make_chunk(text: str, source: str, doc_type: str) -> dict:
    return {
        "text":     text,
        "tables":   [],
        "images":   [],
        "metadata": {"source": source, "type": doc_type},
    }
