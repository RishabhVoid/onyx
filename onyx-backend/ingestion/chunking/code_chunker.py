"""
File-level code chunker.
Each code file becomes one chunk, with path prepended as context.
Large files are split at line boundaries while keeping path context.
"""

from typing import List
from config import CHUNK_MAX_CHARS

def chunk_code_file(content: str, path: str, source: str, doc_type: str = "code") -> List[dict]:
    """
    Chunk a code file into one or more pieces.
    - Small files  → single chunk
    - Large files  → split at CHUNK_MAX_CHARS boundary, prefix each with path
    """
    if not content.strip():
        return []

    header = f"File: {path}\n\n"
    full_text = header + content

    if len(full_text) <= CHUNK_MAX_CHARS:
        return [{
            "text":     full_text,
            "tables":   [],
            "images":   [],
            "metadata": {"source": source, "type": doc_type, "path": path}
        }]

    chunks = []
    lines = content.split("\n")
    current = header

    for line in lines:
        if len(current) + len(line) + 1 > CHUNK_MAX_CHARS:
            if current.strip():
                chunks.append({
                    "text":     current.rstrip(),
                    "tables":   [],
                    "images":   [],
                    "metadata": {"source": source, "type": doc_type, "path": path}
                })
            current = f"File: {path} (continued)\n\n{line}\n"
        else:
            current += line + "\n"

    if current.strip():
        chunks.append({
            "text":     current.rstrip(),
            "tables":   [],
            "images":   [],
            "metadata": {"source": source, "type": doc_type, "path": path}
        })

    print(f"INFO: Code chunker split {path} into {len(chunks)} chunk(s)")
    return chunks
