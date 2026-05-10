"""
DOCX ingestion using python-docx — replaces unstructured.
Iterates paragraphs and tables directly, fast and pure Python.
"""

from typing import List
from pathlib import Path

from config import CHUNK_MAX_CHARS

def ingest_docx(file_path: str) -> List[dict]:
    """
    Ingest a DOCX file using python-docx.
    Returns list of raw chunk dicts.
    """
    from docx import Document

    print("INFO: " + f"Ingesting DOCX: {file_path}")
    doc = Document(file_path)

    text_parts: List[str] = []
    for para in doc.paragraphs:
        t = para.text.strip()
        if t:
            text_parts.append(t)
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                text_parts.append(row_text)

    full_text = "\n\n".join(text_parts)
    chunks = _chunk_text(full_text, source=file_path, doc_type="docx")
    print("INFO: " + f"DOCX produced {len(chunks)} chunks from {Path(file_path).name}")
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
