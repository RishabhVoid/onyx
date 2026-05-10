"""
AI summarization and enrichment for ingested content.

  enrich_chunk()         — for PDF/DOCX chunks with tables/images (unchanged)
  explain_code_chunk()   — plain-English explanation of code chunks (GitHub)
  summarize_web_page()   — page-level summary for web link chunks
"""

from typing import List

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

_llm = None
_llm_mini = None

def _get_llm():
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(model="gpt-4o", temperature=0)
    return _llm

def _get_llm_mini():
    global _llm_mini
    if _llm_mini is None:
        _llm_mini = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    return _llm_mini

def enrich_chunk(chunk: dict) -> str:
    """
    If chunk has tables or images, generate an AI summary.
    If pure text, return the text as-is.

    Returns the final string content to embed.
    """
    has_tables = bool(chunk.get("tables"))
    has_images = bool(chunk.get("images"))

    if not has_tables and not has_images:
        return chunk["text"]

    print("INFO: "
        f"AI summarizing chunk — "
        f"tables={len(chunk['tables'])}, images={len(chunk['images'])}"
    )

    try:
        return _generate_summary(
            text=chunk["text"],
            tables=chunk["tables"],
            images=chunk["images"]
        )
    except Exception as e:
        print("WARNING: " + f"AI summary failed, using raw text: {e}")
        return chunk["text"]

def _generate_summary(text: str, tables: List[str], images: List[str]) -> str:
    """Call GPT-4o with text + tables + images to generate searchable summary."""
    llm = _get_llm()

    prompt = f"""You are creating a searchable description for document retrieval.

TEXT CONTENT:
{text}

"""
    if tables:
        prompt += "TABLES:\n"
        for i, table in enumerate(tables):
            prompt += f"Table {i+1}:\n{table}\n\n"

    prompt += """YOUR TASK:
Generate a comprehensive, searchable description covering:
1. Key facts, numbers, and data points from text and tables
2. Main topics and concepts discussed
3. Questions this content could answer
4. Visual content described (charts, diagrams, patterns)
5. Alternative search terms a researcher might use

Be detailed and prioritize findability.

SEARCHABLE DESCRIPTION:"""

    message_content = [{"type": "text", "text": prompt}]

    for image_b64 in images:
        message_content.append({
            "type":      "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
        })

    response = llm.invoke([HumanMessage(content=message_content)])
    return response.content

def explain_code_chunk(chunk: dict) -> str:
    """
    Generate a plain-English explanation for a code chunk from a GitHub repo.

    Returns a combined string:
        [EXPLANATION]
        <plain-English explanation>

        [CODE]
        ```<lang>
        <raw code>
        ```

    This is what gets embedded — natural-language queries match the explanation,
    and the code block is always returned alongside it.
    """
    code_text = chunk["text"]
    path      = chunk.get("metadata", {}).get("path", "")
    language  = _ext_to_lang(chunk.get("metadata", {}).get("language", ""))

    prompt = f"""You are a senior software engineer explaining code to a teammate.

FILE: {path}

CODE:
```{language}
{code_text}
```

Write a clear, plain-English explanation covering:
1. What this code does (purpose / responsibility)
2. Key functions, classes, or logic blocks and what each does
3. Important design decisions or patterns used
4. Any notable dependencies or external calls
5. Questions a developer might ask that this code answers

Be concise but thorough. Do not repeat the code — only explain it.

EXPLANATION:"""

    try:
        llm = _get_llm_mini()
        response = llm.invoke([HumanMessage(content=[{"type": "text", "text": prompt}])])
        explanation = response.content.strip()
    except Exception as e:
        print(f"WARNING: Code explanation failed for {path}: {e}")
        explanation = f"Code file: {path}"

    combined = (
        f"[EXPLANATION]\n{explanation}\n\n"
        f"[CODE]\n```{language}\n{code_text}\n```"
    )
    return combined

def summarize_web_page(chunks: List[dict], url: str) -> str:
    """
    Generate a 2–4 sentence summary for an entire web page
    using the text from all its chunks.

    Returns summary string to be stored as a 'web_summary' chunk.
    """
    combined_text = ""
    for c in chunks:
        combined_text += c["text"] + "\n\n"
        if len(combined_text) > 3000:
            break
    combined_text = combined_text[:3000]

    prompt = f"""You are summarizing a web page for a knowledge base.

URL: {url}

PAGE CONTENT (excerpt):
{combined_text}

Write a concise 2–4 sentence summary that:
1. States what this page is about
2. Lists the main topics or sections covered
3. Notes the intended audience or use case if clear

SUMMARY:"""

    try:
        llm = _get_llm_mini()
        response = llm.invoke([HumanMessage(content=[{"type": "text", "text": prompt}])])
        return response.content.strip()
    except Exception as e:
        print(f"WARNING: Web page summary failed for {url}: {e}")
        return f"Content from: {url}"

def _ext_to_lang(ext: str) -> str:
    """Map file extension to markdown code fence language label."""
    mapping = {
        ".py":    "python",
        ".js":    "javascript",
        ".ts":    "typescript",
        ".jsx":   "jsx",
        ".tsx":   "tsx",
        ".java":  "java",
        ".cpp":   "cpp",
        ".c":     "c",
        ".h":     "c",
        ".go":    "go",
        ".rs":    "rust",
        ".rb":    "ruby",
        ".php":   "php",
        ".swift": "swift",
        ".kt":    "kotlin",
        ".scala": "scala",
        ".r":     "r",
        ".m":     "matlab",
        ".sh":    "bash",
        ".yaml":  "yaml",
        ".yml":   "yaml",
        ".json":  "json",
        ".sql":   "sql",
        ".html":  "html",
        ".css":   "css",
    }
    return mapping.get(ext.lower(), "")
