from pathlib import Path
from typing import List

def route_source(source: str) -> List[dict]:
    source_type = _detect_type(source)

    if source_type == "pdf":
        from ingestion.handlers.pdf_handler import ingest_pdf
        return ingest_pdf(source)

    if source_type == "docx":
        from ingestion.handlers.docx_handler import ingest_docx
        return ingest_docx(source)

    if source_type in ("text", "markdown"):
        from ingestion.handlers.text_handler import ingest_text
        return ingest_text(source)

    if source_type == "csv":
        from ingestion.handlers.csv_handler import ingest_csv
        return ingest_csv(source)

    if source_type == "json":
        from ingestion.handlers.injest_json import ingest_json
        return ingest_json(source)

    if source_type == "sql":
        from ingestion.handlers.injest_sql import ingest_sql
        return ingest_sql(source)

    if source_type == "github":
        from ingestion.handlers.github_handler import ingest_github
        return ingest_github(source)

    if source_type == "web_link":
        from ingestion.handlers.link_handler import ingest_link
        return ingest_link(source)

    print(f"WARNING: Unsupported source type for: {source}")
    return []

def _detect_type(source: str) -> str:
    s = source.lower().strip()

    if "github.com" in s:
        return "github"

    if s.startswith("http://") or s.startswith("https://"):
        return "web_link"

    ext = Path(source).suffix.lower()

    if ext == ".pdf":
        return "pdf"

    if ext in (".docx", ".doc"):
        return "docx"

    if ext == ".txt":
        return "text"

    if ext in (".md", ".rst"):
        return "markdown"

    if ext == ".csv":
        return "csv"

    if ext == ".json":
        return "json"

    if ext == ".sql":
        return "sql"

    return "unknown"
