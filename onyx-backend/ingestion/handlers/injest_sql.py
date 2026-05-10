from typing import List

from config import CHUNK_MAX_CHARS

def ingest_sql(source: str) -> List[dict]:
    with open(source, "r", encoding="utf-8") as f:
        content = f.read()

    statements = _split_sql_statements(content)
    return _chunk_statements(statements, source, "sql")

def _split_sql_statements(content: str) -> List[str]:
    statements: List[str] = []
    current: List[str] = []

    in_single = False
    in_double = False
    in_backtick = False

    i = 0
    while i < len(content):
        ch = content[i]
        prev = content[i - 1] if i > 0 else ""

        if ch == "'" and not in_double and not in_backtick and prev != "\\":
            in_single = not in_single
        elif ch == '"' and not in_single and not in_backtick and prev != "\\":
            in_double = not in_double
        elif ch == "`" and not in_single and not in_double and prev != "\\":
            in_backtick = not in_backtick

        if ch == ";" and not in_single and not in_double and not in_backtick:
            statement = "".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
        else:
            current.append(ch)

        i += 1

    tail = "".join(current).strip()
    if tail:
        statements.append(tail)

    return statements

def _chunk_statements(statements: List[str], source: str, doc_type: str) -> List[dict]:
    chunks: List[dict] = []

    for statement in statements:
        statement = statement.strip()
        if not statement:
            continue

        if len(statement) <= CHUNK_MAX_CHARS:
            chunks.append(_make_chunk(statement, source, doc_type))
            continue

        start = 0
        while start < len(statement):
            part = statement[start:start + CHUNK_MAX_CHARS].strip()
            if part:
                chunks.append(_make_chunk(part, source, doc_type))
            start += CHUNK_MAX_CHARS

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
