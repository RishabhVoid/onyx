"""
Orchestrates the full ingestion pipeline for a single source.

One source = one file path OR one URL.
Handles routing, enrichment, and MongoDB vector storage.
"""

from typing import List, Tuple

from ingestion.router import route_source
from ingestion.enrichment.ai_summarizer import enrich_chunk
from ingestion.storage.mongo_vector_store import store_chunks

def run_ingestion(
    source: str,
    project_id: str,
    user_id: str,
) -> Tuple[int, List[str]]:
    """
    Ingest one source (file path or URL) into the project's ChromaDB collection.
    Returns (number_of_chunks_stored, list_of_chunk_ids).
    """
    print("INFO: " + f"Starting ingestion: {source} → project {project_id}")
    raw_chunks = route_source(source)
    if not raw_chunks:
        print("WARNING: " + f"No chunks extracted from {source}")
        return 0, []
    enriched = []

    import concurrent.futures
    max_workers = min(8, len(raw_chunks))
    print(f"INFO: Enriching {len(raw_chunks)} chunks with {max_workers} workers...")

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_chunk = {executor.submit(enrich_chunk, chunk): chunk for chunk in raw_chunks}

        for future in concurrent.futures.as_completed(future_to_chunk):
            original_chunk = future_to_chunk[future]
            try:
                enriched_content = future.result()
                enriched.append({
                    "content":  enriched_content,
                    "original": original_chunk
                })
            except Exception as exc:
                print(f"WARNING: Chunk enrichment failed: {exc}")
                enriched.append({
                    "content": original_chunk["text"],
                    "original": original_chunk
                })
    count, chunk_ids = store_chunks(enriched, project_id)

    print("INFO: " + f"Ingestion complete: {source} → {count} chunks stored")
    return count, chunk_ids
