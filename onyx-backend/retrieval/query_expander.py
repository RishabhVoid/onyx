"""
Query expansion for FIRE retrieval.

Techniques:
1. HyDE (Hypothetical Document Embeddings) — generate a fake answer to embed
2. Multi-query expansion — rephrase the question multiple ways

Both improve recall by increasing the chance of matching relevant chunks.
"""

from typing import List

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

_llm = None

def _get_llm():
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)
    return _llm

def expand_query(query: str) -> List[str]:
    """
    Return a list of additional queries to search alongside the original.
    Combines HyDE document + multi-query rephrases.
    Falls back to empty list if LLM call fails.
    """
    expanded = []
    hyde_doc = _generate_hyde(query)
    if hyde_doc:
        expanded.append(hyde_doc)
    variants = _generate_variants(query)
    expanded.extend(variants)

    return expanded

def _generate_hyde(query: str) -> str:
    """Generate a hypothetical document (answer) for the query."""
    try:
        llm = _get_llm()
        prompt = (
            "Write a concise, factual paragraph that directly answers the following question. "
            "Write as if you are explaining to an expert. Be specific with details.\n\n"
            f"Question: {query}\n\nAnswer:"
        )
        response = llm.invoke([HumanMessage(content=prompt)])
        hyde_text = response.content.strip()
        print("DEBUG: " + f"HyDE generated ({len(hyde_text)} chars)")
        return hyde_text
    except Exception as e:
        print("WARNING: " + f"HyDE expansion failed: {e}")
        return ""

def _generate_variants(query: str) -> List[str]:
    """Generate alternative phrasings of the query."""
    try:
        llm = _get_llm()
        prompt = (
            "Generate 2 alternative ways to ask the following question. "
            "Output ONLY the questions, one per line, no numbering or bullets.\n\n"
            f"Original question: {query}\n\nAlternatives:"
        )
        response = llm.invoke([HumanMessage(content=prompt)])
        lines = [l.strip() for l in response.content.strip().split("\n") if l.strip()]
        print("DEBUG: " + f"Multi-query variants: {lines}")
        return lines[:2]
    except Exception as e:
        print("WARNING: " + f"Multi-query expansion failed: {e}")
        return []
