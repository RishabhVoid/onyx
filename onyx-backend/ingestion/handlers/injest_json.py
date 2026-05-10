from typing import Any, List
import json

from config import CHUNK_MAX_CHARS

def ingest_json(source: str) -> List[dict]:
    with open(source, "r", encoding="utf-8") as f:
        data = json.load(f)

    units = _to_units(data)
    return _chunk_units(units, source, "json")

def _to_units(data: Any) -> List[str]:
    if isinstance(data, list):
        return [json.dumps(item, ensure_ascii=False) for item in data]
    if isinstance(data, dict):
        return [f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in data.items()]
    return [json.dumps(data, ensure_ascii=False)]

def _chunk_units(units: List[str], source: str, doc_type: str) -> List[dict]:
    chunks: List[dict] = []
    current = ""

    for unit in units:
        unit = unit.strip()
        if not unit:
            continue

        if len(current) + len(unit) + 2 <= CHUNK_MAX_CHARS:
            current = f"{current}\n\n{unit}".strip()
            continue

        if current:
            chunks.append(_make_chunk(current, source, doc_type))

        if len(unit) <= CHUNK_MAX_CHARS:
            current = unit
            continue

        start = 0
        while start < len(unit):
            part = unit[start:start + CHUNK_MAX_CHARS].strip()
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
