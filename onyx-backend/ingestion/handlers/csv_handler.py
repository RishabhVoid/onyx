from typing import List
import csv

from config import CHUNK_MAX_CHARS

def ingest_csv(source: str) -> List[dict]:
    rows: List[str] = []

    with open(source, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            text = " | ".join(f"{key}: {value}" for key, value in row.items())
            rows.append(text)

    return _chunk_rows(rows, source, "csv")

def _chunk_rows(rows: List[str], source: str, doc_type: str) -> List[dict]:
    chunks: List[dict] = []
    current = ""

    for row in rows:
        row = row.strip()
        if not row:
            continue

        if len(current) + len(row) + 1 <= CHUNK_MAX_CHARS:
            current = f"{current}\n{row}".strip()
            continue

        if current:
            chunks.append(_make_chunk(current, source, doc_type))

        if len(row) <= CHUNK_MAX_CHARS:
            current = row
            continue

        start = 0
        while start < len(row):
            part = row[start:start + CHUNK_MAX_CHARS].strip()
            if part:
                chunks.append(_make_chunk(part, source, doc_type))
            start += CHUNK_MAX_CHARS
        current = ""

    if current:
        chunks.append(_make_chunk(current, source, doc_type))

    return chunks

def _make_chunk(text: str, source: str, doc_type: str) -> dict:
    return {
        "text": text,
        "tables": [],
        "images": [],
        "metadata": {
            "source": source,
            "type": doc_type,
        },
    }
