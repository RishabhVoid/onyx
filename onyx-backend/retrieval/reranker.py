"""
GPT-4o-mini listwise reranker for FIRE retrieval.

Replaces Cohere with a GPT-based cross-encoder approach:
- Sends query + all candidate snippets to GPT-4o-mini
- Asks it to return a ranked list of indices (most → least relevant)
- Falls back to score-sorted order if the LLM call fails

Using GPT-4o-mini keeps costs minimal while still outperforming pure
vector similarity for nuanced relevance judgements.
"""

import json
from typing import List, Dict, Any

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from config import RERANK_TOP_N

_llm = None

def _get_llm():
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    return _llm

def rerank(query: str, candidates: List[Dict[str, Any]], top_n: int = RERANK_TOP_N) -> List[Dict[str, Any]]:
    """
    Rerank candidate chunks using GPT-4o-mini listwise ranking.
    Returns top-N results sorted by GPT-assigned relevance.

    Each result dict:
    {
        "id":       str,
        "content":  str,
        "metadata": dict,
        "score":    float,
        "source":   str,
        "type":     str
    }
    """
    if not candidates:
        return []

    if len(candidates) == 1:
        return _format_results(candidates, top_n)

    try:
        ranked_indices = _gpt_rank(query, candidates)
        reranked = [candidates[i] for i in ranked_indices if i < len(candidates)]
        total = len(reranked)
        for rank, doc in enumerate(reranked):
            doc = doc.copy()
            doc["score"] = round(1.0 - (rank / total), 4)
            reranked[rank] = doc

        print("INFO: " + f"GPT rerank: {len(candidates)} → {len(reranked[:top_n])} results")
        return _format_results(reranked, top_n)

    except Exception as e:
        print("WARNING: " + f"GPT rerank failed ({e}) — using RRF score order")
        return _format_results(candidates, top_n)

def _gpt_rank(query: str, candidates: List[Dict[str, Any]]) -> List[int]:
    """
    Ask GPT-4o-mini to rank candidates by relevance to the query.
    Returns a list of 0-based candidate indices ordered best → worst.
    """
    llm = _get_llm()
    snippets = []
    for i, c in enumerate(candidates):
        text = (c.get("content") or "")[:400].replace("\n", " ")
        snippets.append(f"[{i}] {text}")

    snippets_str = "\n\n".join(snippets)

    prompt = f"""You are a relevance ranking assistant.

QUERY: {query}

PASSAGES (each prefixed with its index):
{snippets_str}

TASK: Rank the passages from most to least relevant to the QUERY.
Return ONLY a JSON array of the indices in order of relevance (best first).
Example output: [2, 0, 4, 1, 3]
Do not include any explanation, just the JSON array.

RANKED INDICES:"""

    response = llm.invoke([HumanMessage(content=prompt)])
    raw = response.content.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1].strip()
        if raw.startswith("json"):
            raw = raw[4:].strip()

    indices = json.loads(raw)
    return [int(i) for i in indices]

def _format_results(results: List[Dict[str, Any]], top_n: int) -> List[Dict[str, Any]]:
    """Standardise result shape for the API response."""
    formatted = []
    for r in results[:top_n]:
        meta = r.get("metadata", {})
        formatted.append({
            "id":       r.get("id", ""),
            "content":  r.get("content", ""),
            "metadata": meta,
            "score":    round(r.get("score", 0.0), 4),
            "source":   meta.get("source", ""),
            "type":     meta.get("type", ""),
        })
    return formatted
