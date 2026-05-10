"""
GitHub repository ingestion.

Strategy:
- Code files (.py, .js, .ts etc.)  → one chunk per file (file-level context)
- Doc files (.md, .rst, .txt etc.) → semantic paragraph chunking
- Jupyter notebooks (.ipynb)       → extract cells, chunk by cell groups
- Skip binary files, lock files, build artifacts

Uses PyGitHub API to traverse the tree without cloning locally.
Falls back to git clone for large repos or private repos.
"""

import base64
import json
from typing import List
from pathlib import Path

from config import (
    GITHUB_TOKEN,
    GITHUB_SKIP_EXTENSIONS,
    GITHUB_CODE_EXTENSIONS,
    GITHUB_DOC_EXTENSIONS,
    CHUNK_MAX_CHARS
)
from ingestion.enrichment.ai_summarizer import explain_code_chunk

def ingest_github(repo_url: str) -> List[dict]:
    print(f"\n[ingest_github] START — url={repo_url}")

    owner, repo_name, branch = _parse_github_url(repo_url)
    print(f"[ingest_github] Parsed — owner={owner!r}, repo={repo_name!r}, branch={branch!r}")

    if not owner or not repo_name:
        print("[ingest_github] ERROR: could not parse URL, returning []")
        return []

    try:
        from github import Github
        print(f"[ingest_github] PyGithub imported OK — token present: {bool(GITHUB_TOKEN)}")

        g = Github(GITHUB_TOKEN) if GITHUB_TOKEN else Github()
        repo = g.get_repo(f"{owner}/{repo_name}")
        print(f"[ingest_github] Repo fetched: {repo.full_name}")

        if not branch:
            branch = repo.default_branch
            print(f"[ingest_github] Branch defaulted to: {branch!r}")

        contents = _get_all_files(repo, branch)
        print(f"[ingest_github] Files to process: {len(contents)}")
        if contents:
            ext_counts = {}
            for f in contents:
                ext_counts[f['ext']] = ext_counts.get(f['ext'], 0) + 1
            print(f"[ingest_github] Extension breakdown: {ext_counts}")

        import concurrent.futures
        import itertools

        all_chunks = []
        if contents:
            max_workers = min(16, len(contents))
            print(f"[ingest_github] Processing {len(contents)} files with {max_workers} workers...")

            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_file = {
                    executor.submit(_process_file, f_info, repo_url, repo, branch): f_info
                    for f_info in contents
                }

                for future in concurrent.futures.as_completed(future_to_file):
                    try:
                        chunks = future.result()
                        all_chunks.extend(chunks)
                    except Exception as exc:
                        f_info = future_to_file[future]
                        print(f"[ingest_github] Exception processing {f_info['path']}: {exc}")

        print(f"[ingest_github] DONE — total chunks: {len(all_chunks)}")
        return all_chunks

    except ImportError as e:
        print(f"[ingest_github] ImportError: {e}")
        return []
    except Exception as e:
        print(f"[ingest_github] EXCEPTION: {type(e).__name__}: {e}")
        return []

def _parse_github_url(url: str):
    import re
    pattern = r"github\.com/([^/]+)/([^/]+)(?:/tree/([^/]+))?"
    match = re.search(pattern, url)
    if not match:
        print(f"[_parse_github_url] No match for URL: {url!r}")
        return None, None, None
    return match.group(1), match.group(2).rstrip(".git"), match.group(3)

def _get_all_files(repo, branch: str) -> List[dict]:
    print(f"\n[_get_all_files] Fetching tree — branch={branch!r}")
    processable = []
    skipped_ext = {}
    skipped_size = []

    try:
        tree = repo.get_git_tree(branch, recursive=True)
        total_blobs = sum(1 for i in tree.tree if i.type == "blob")
        print(f"[_get_all_files] Total blobs in tree: {total_blobs}")
        print(f"[_get_all_files] GITHUB_SKIP_EXTENSIONS: {GITHUB_SKIP_EXTENSIONS}")
        print(f"[_get_all_files] GITHUB_CODE_EXTENSIONS: {GITHUB_CODE_EXTENSIONS}")
        print(f"[_get_all_files] GITHUB_DOC_EXTENSIONS:  {GITHUB_DOC_EXTENSIONS}")
        print(f"[_get_all_files] CHUNK_MAX_CHARS: {CHUNK_MAX_CHARS}")

        for item in tree.tree:
            if item.type != "blob":
                continue

            path = Path(item.path)
            ext = path.suffix.lower()

            if ext in GITHUB_SKIP_EXTENSIONS:
                skipped_ext[ext] = skipped_ext.get(ext, 0) + 1
                continue

            if item.size is not None and item.size > 500_000:
                skipped_size.append(item.path)
                continue

            processable.append({
                "path": item.path,
                "sha":  item.sha,
                "size": item.size,
                "ext":  ext
            })

        print(f"[_get_all_files] Skipped by extension: {skipped_ext}")
        if skipped_size:
            print(f"[_get_all_files] Skipped (too large): {skipped_size}")
        print(f"[_get_all_files] Processable count: {len(processable)}")

    except Exception as e:
        print(f"[_get_all_files] EXCEPTION: {type(e).__name__}: {e}")

    return processable

def _process_file(file_info: dict, repo_url: str, repo, branch: str) -> List[dict]:
    path = file_info["path"]
    ext  = file_info["ext"]
    print(f"\n[_process_file] {path!r} (ext={ext!r}, size={file_info['size']})")

    try:
        file_content = repo.get_git_blob(file_info["sha"])
        print(f"[_process_file] Blob encoding: {file_content.encoding!r}, raw length: {len(file_content.content)}")

        if file_content.encoding == "base64":
            raw = base64.b64decode(file_content.content).decode("utf-8", errors="replace")
        else:
            raw = file_content.content

        print(f"[_process_file] Decoded length: {len(raw)} chars, blank: {not raw.strip()}")

    except Exception as e:
        print(f"[_process_file] EXCEPTION fetching blob: {type(e).__name__}: {e}")
        return []

    source = f"{repo_url}/blob/{branch}/{path}"

    if ext == ".ipynb":
        print(f"[_process_file] → _chunk_notebook")
        chunks = _chunk_notebook(raw, source)
    elif ext in GITHUB_CODE_EXTENSIONS:
        print(f"[_process_file] → _chunk_code_file")
        chunks = _chunk_code_file(raw, path, source)
    elif ext in GITHUB_DOC_EXTENSIONS:
        print(f"[_process_file] → _chunk_doc_file")
        chunks = _chunk_doc_file(raw, source)
    else:
        print(f"[_process_file] → plain text fallback (ext {ext!r} not in code or doc sets)")
        if raw.strip():
            chunks = [{
                "text":     raw[:CHUNK_MAX_CHARS],
                "tables":   [],
                "images":   [],
                "metadata": {"source": source, "type": "github_file", "path": path}
            }]
        else:
            print(f"[_process_file] Empty content, skipping")
            chunks = []

    print(f"[_process_file] → produced {len(chunks)} chunk(s)")
    return chunks

def _chunk_code_file(content: str, path: str, source: str) -> List[dict]:
    if not content.strip():
        print(f"[_chunk_code_file] Empty content for {path!r}")
        return []

    ext = Path(path).suffix.lower()
    text = f"File: {path}\n\n{content}"
    print(f"[_chunk_code_file] {path!r} — text length: {len(text)}, CHUNK_MAX_CHARS: {CHUNK_MAX_CHARS}")

    raw_chunks = []

    if len(text) <= CHUNK_MAX_CHARS:
        print(f"[_chunk_code_file] Single chunk")
        raw_chunks = [{
            "text":     text,
            "tables":   [],
            "images":   [],
            "metadata": {"source": source, "type": "github_code", "path": path, "language": ext}
        }]
    else:
        lines = content.split("\n")
        current = f"File: {path}\n\n"
        for line in lines:
            if len(current) + len(line) > CHUNK_MAX_CHARS:
                if current.strip():
                    raw_chunks.append({
                        "text":     current,
                        "tables":   [],
                        "images":   [],
                        "metadata": {"source": source, "type": "github_code", "path": path, "language": ext}
                    })
                current = f"File: {path} (continued)\n\n{line}\n"
            else:
                current += line + "\n"

        if current.strip():
            raw_chunks.append({
                "text":     current,
                "tables":   [],
                "images":   [],
                "metadata": {"source": source, "type": "github_code", "path": path, "language": ext}
            })

        print(f"[_chunk_code_file] Split into {len(raw_chunks)} chunks")
    enriched_chunks = []
    for chunk in raw_chunks:
        print(f"[_chunk_code_file] Generating explanation for {path!r}")
        explained_text = explain_code_chunk(chunk)
        enriched_chunks.append({
            "text":     explained_text,
            "tables":   [],
            "images":   [],
            "metadata": {
                **chunk["metadata"],
                "has_explanation": True,
            }
        })

    return enriched_chunks

def _chunk_doc_file(content: str, source: str) -> List[dict]:
    print(f"[_chunk_doc_file] content length: {len(content)}")
    try:
        from ingestion.handlers.link_handler import _chunk_markdown
        print(f"[_chunk_doc_file] _chunk_markdown imported OK")
    except ImportError as e:
        print(f"[_chunk_doc_file] ImportError: {e}")
        raise

    chunks = _chunk_markdown(content, source)
    print(f"[_chunk_doc_file] _chunk_markdown returned {len(chunks)} chunks")
    for c in chunks:
        c["metadata"]["type"] = "github_doc"
    return chunks

def _chunk_notebook(content: str, source: str) -> List[dict]:
    print(f"[_chunk_notebook] content length: {len(content)}")
    try:
        nb = json.loads(content)
        cells = nb.get("cells", [])
        print(f"[_chunk_notebook] Parsed OK — {len(cells)} cells")
    except json.JSONDecodeError as e:
        print(f"[_chunk_notebook] JSON parse error: {e}")
        return []

    chunks = []
    group = ""

    for i, cell in enumerate(cells):
        cell_type = cell.get("cell_type", "")
        source_lines = cell.get("source", [])
        cell_text = "".join(source_lines)

        if not cell_text.strip():
            print(f"[_chunk_notebook] Cell {i} ({cell_type}) is empty, skipping")
            continue

        prefix = "# Code\n" if cell_type == "code" else "# Markdown\n"
        cell_content = f"{prefix}{cell_text}\n\n"

        if len(group) + len(cell_content) > CHUNK_MAX_CHARS:
            if group.strip():
                chunks.append({
                    "text":     group.strip(),
                    "tables":   [],
                    "images":   [],
                    "metadata": {"source": source, "type": "github_notebook"}
                })
                print(f"[_chunk_notebook] Flushed chunk at cell {i}, group size was {len(group)}")
            group = cell_content
        else:
            group += cell_content

    if group.strip():
        chunks.append({
            "text":     group.strip(),
            "tables":   [],
            "images":   [],
            "metadata": {"source": source, "type": "github_notebook"}
        })

    print(f"[_chunk_notebook] Total chunks: {len(chunks)}")
    return chunks
