"""
PDF ingestion using pdfplumber — the most reliable Python PDF extractor.
Built on pdfminer.six; handles complex layouts, tables, rotated text.
Falls back to PyMuPDF if pdfplumber finds nothing.
"""

from typing import List
from pathlib import Path

from config import CHUNK_MAX_CHARS

def ingest_pdf(file_path: str) -> List[dict]:
    """
    Ingest a PDF using pdfplumber (primary) + PyMuPDF fallback.
    Returns list of raw chunk dicts.
    """
    print("INFO: " + f"Ingesting PDF: {file_path}")

    text = _extract_with_pdfplumber(file_path)

    if not text.strip():
        print("WARNING: " + f"pdfplumber got no text, trying PyMuPDF fallback for: {file_path}")
        text = _extract_with_pymupdf(file_path)

    if not text.strip():
        print("WARNING: " + f"No text extracted from PDF: {file_path} — may be image-only/encrypted")
        return []

    chunks = _chunk_text(text, source=file_path, doc_type="pdf")
    print("INFO: " + f"PDF produced {len(chunks)} chunks from {Path(file_path).name}")
    return chunks

def _extract_with_pdfplumber(file_path: str) -> str:
    """
    Extract text via pdfplumber.
    Handles text, multi-column layouts, and tables.
    """
    import pdfplumber

    parts: List[str] = []

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text(x_tolerance=2, y_tolerance=2) or ""
            if page_text.strip():
                parts.append(page_text.strip())
            try:
                for table in page.extract_tables():
                    for row in table:
                        row_text = " | ".join(
                            str(cell or "").strip()
                            for cell in row
                            if str(cell or "").strip()
                        )
                        if row_text:
                            parts.append(row_text)
            except Exception:
                pass

    return "\n\n".join(parts)

def _extract_with_pymupdf(file_path: str) -> str:
    """
    PyMuPDF fallback using rawdict character-level extraction.
    Handles PDFs that pdfminer struggles with.
    """
    import fitz

    parts: List[str] = []
    doc = fitz.open(file_path)

    for page in doc:
        try:
            rawdict = page.get_text("rawdict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
            page_words = []
            for block in rawdict.get("blocks", []):
                if block.get("type") == 0:  # text block
                    for line in block.get("lines", []):
                        line_text = "".join(
                            span.get("text", "") for span in line.get("spans", [])
                        ).strip()
                        if line_text:
                            page_words.append(line_text)
            if page_words:
                parts.append("\n".join(page_words))
        except Exception:
            try:
                words = page.get_text("words")
                if words:
                    parts.append(" ".join(w[4] for w in words))
            except Exception:
                pass

    doc.close()
    return "\n\n".join(parts)

def _chunk_text(text: str, source: str, doc_type: str) -> List[dict]:
    """Split text at paragraph boundaries into CHUNK_MAX_CHARS chunks."""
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
