"""
Improved link ingestion using requests + BeautifulSoup as primary,
with crawl4ai as optional enhancement.

Handles:
- Regular web pages
- JavaScript-heavy sites (falls back to requests)
- Structured section extraction keyed to headings (h1-h4)
- Page-level AI summary prepended as a 'web_summary' chunk
- Cleans boilerplate (nav, footer, ads) before chunking
- Raises CrawlError with a user-friendly message when crawling is impossible
"""

import re
import time
from typing import List
from urllib.parse import urlparse

_UNWANTED_TAGS = [
    "script", "style", "nav", "footer", "header",
    "aside", "noscript", "iframe", "svg", "form",
    "button", "meta", "link", "head",
]

HEADING_TAGS = ["h1", "h2", "h3", "h4"]
_BLOCK_INDICATORS = [
    "access denied", "403 forbidden", "captcha", "are you a robot",
    "enable javascript", "cf-browser-verification", "please verify",
    "cloudflare", "just a moment", "ddos protection", "checking your browser",
    "this site requires javascript", "please enable cookies",
]

_MIN_CONTENT_CHARS = 200  # pages with less than this are considered empty/blocked

class CrawlError(Exception):
    """Raised when a URL cannot be meaningfully crawled."""
    pass

def ingest_link(url: str) -> List[dict]:
    """
    Crawl a web page and return structured chunks for ingestion.
    Tries requests+BeautifulSoup first, falls back to crawl4ai.

    Raises CrawlError with a descriptive reason if the page cannot be ingested.
    """
    print(f"INFO: Ingesting link: {url}")
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise CrawlError(f"'{url}' is not a valid URL. Please include http:// or https://.")
    soup, fetch_error = _get_soup(url)

    if soup is not None:
        page_text = soup.get_text(separator=" ", strip=True).lower()
        if len(page_text) < _MIN_CONTENT_CHARS:
            raise CrawlError(
                f"The page at {url} returned almost no content. "
                "It may require login or is blocking automated access."
            )
        for indicator in _BLOCK_INDICATORS:
            if indicator in page_text[:2000]:
                raise CrawlError(
                    f"The page at {url} appears to be blocking automated crawlers "
                    f"(detected: '{indicator}'). Try a different URL or paste the content directly."
                )

        chunks = _extract_structured_chunks(soup, url)
        if len(chunks) < 2:
            text = _soup_to_text(soup)
            chunks = _chunk_text(text, source=url)
    else:
        print(f"INFO: BeautifulSoup failed ({fetch_error}), trying crawl4ai for {url}")
        text = _crawl_with_crawl4ai(url)
        if not text or len(text.strip()) < _MIN_CONTENT_CHARS:
            if fetch_error and any(c in fetch_error for c in ["403", "401", "429"]):
                raise CrawlError(
                    f"Access denied for {url} (HTTP {fetch_error}). "
                    "The site is blocking automated access, requires authentication, "
                    "or has rate-limited this request."
                )
            elif fetch_error and "timeout" in fetch_error.lower():
                raise CrawlError(
                    f"Request to {url} timed out. "
                    "The server may be slow or unreachable. Try again in a moment."
                )
            else:
                raise CrawlError(
                    f"Could not extract any content from {url}. "
                    "The page may require JavaScript, a login, or may be blocking crawlers. "
                    f"Reason: {fetch_error or 'unknown'}"
                )
        chunks = _chunk_text(text, source=url)

    if not chunks:
        raise CrawlError(
            f"The page at {url} was fetched but contained no indexable text content. "
            "It may be an image, PDF, or empty page."
        )

    print(f"INFO: Link handler extracted {len(chunks)} chunks from {url}")
    summary_chunk = _build_summary_chunk(chunks, url)
    return [summary_chunk] + chunks

def _get_soup(url: str):
    """
    Fetch with requests+BeautifulSoup.
    Returns (soup, None) on success or (None, error_str) on failure.
    """
    try:
        import requests
        from bs4 import BeautifulSoup, Comment

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

        resp = requests.get(url, headers=headers, timeout=20, allow_redirects=True)
        if resp.status_code in (401, 403):
            return None, f"{resp.status_code} - Forbidden/Unauthorized"
        if resp.status_code == 429:
            return None, "429 - Rate limited"
        if resp.status_code >= 400:
            return None, f"{resp.status_code} - HTTP error"

        content_type = resp.headers.get("Content-Type", "")
        if "text/html" not in content_type and "application/xhtml" not in content_type:
            return None, f"Unsupported content type: {content_type}"

        soup = BeautifulSoup(resp.text, "html.parser")

        for tag_name in _UNWANTED_TAGS:
            for tag in soup.find_all(tag_name):
                tag.decompose()

        for comment in soup.find_all(string=Comment):
            comment.extract()

        return soup, None

    except requests.exceptions.Timeout:
        return None, "timeout - server did not respond within 20s"
    except requests.exceptions.SSLError as e:
        return None, f"SSL error: {e}"
    except requests.exceptions.ConnectionError as e:
        return None, f"Connection error: {e}"
    except Exception as e:
        return None, str(e)

def _crawl_with_crawl4ai(url: str) -> str:
    """Try crawl4ai for JS-rendered pages. Returns markdown string or ''."""
    try:
        import asyncio
        from crawl4ai import AsyncWebCrawler

        async def _run():
            async with AsyncWebCrawler(verbose=False) as crawler:
                result = await crawler.arun(url=url, bypass_cache=True)
                if result.success:
                    return result.markdown or result.cleaned_html or ""
                return ""

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, _run())
                    return future.result(timeout=30)
            else:
                return loop.run_until_complete(_run())
        except Exception:
            return asyncio.run(_run())

    except ImportError:
        return ""
    except Exception as e:
        print(f"WARNING: crawl4ai failed for {url}: {e}")
        return ""

def _soup_to_text(soup) -> str:
    """Fallback: get plain text from a soup object."""
    main = (
        soup.find("main")
        or soup.find("article")
        or soup.find(id=re.compile(r"content|main|article", re.I))
        or soup.find(class_=re.compile(r"content|main|article|post", re.I))
        or soup.body
        or soup
    )
    text = main.get_text(separator="\n", strip=True) if main else ""
    return re.sub(r"\n{3,}", "\n\n", text).strip()

def _extract_structured_chunks(soup, url: str) -> List[dict]:
    """
    Walk the DOM and split content at heading boundaries (h1-h4).
    Each section becomes a chunk with:
      - section_title:  the heading text
      - section_path:   breadcrumb trail (e.g. "Intro > Setup > Installation")
      - page_title:     <title> tag content

    Returns a list of chunk dicts.
    """
    from bs4 import Tag

    page_title = ""
    title_tag = soup.find("title")
    if title_tag:
        page_title = title_tag.get_text(strip=True)

    domain = urlparse(url).netloc
    main = (
        soup.find("main")
        or soup.find("article")
        or soup.find(id=re.compile(r"content|main|article", re.I))
        or soup.find(class_=re.compile(r"content|main|article|post", re.I))
        or soup.body
        or soup
    )

    if not main:
        return []
    sections = []  # list of (heading_level, heading_text, [content lines])
    current_heading = page_title or url
    current_level = 0
    current_lines = []

    for element in main.descendants:
        if not isinstance(element, Tag):
            continue

        tag_name = element.name.lower() if element.name else ""

        if tag_name in HEADING_TAGS:
            text = "\n".join(current_lines).strip()
            if text:
                sections.append({
                    "level":   current_level,
                    "heading": current_heading,
                    "text":    text,
                })
            current_heading = element.get_text(separator=" ", strip=True)
            current_level = int(tag_name[1])  # h1→1, h2→2, etc.
            current_lines = []

        elif tag_name in ("p", "li", "td", "th", "pre", "blockquote", "code"):
            line = element.get_text(separator=" ", strip=True)
            if line:
                current_lines.append(line)
    text = "\n".join(current_lines).strip()
    if text:
        sections.append({
            "level":   current_level,
            "heading": current_heading,
            "text":    text,
        })

    if not sections:
        return []
    heading_stack: list[tuple[int, str]] = []  # (level, title)
    section_params = []
    for sec in sections:
        level   = sec["level"]
        heading = sec["heading"]
        while heading_stack and heading_stack[-1][0] >= level:
            heading_stack.pop()
        heading_stack.append((level, heading))

        breadcrumb = " > ".join(h for _, h in heading_stack)

        section_params.append({
            "text": sec["text"],
            "source": url,
            "section_title": heading,
            "section_path": breadcrumb,
            "page_title": page_title,
            "domain": domain,
        })

    import concurrent.futures
    chunks = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(section_params))) as executor:
        future_to_idx = {
            executor.submit(
                _chunk_text,
                content=p["text"],
                source=p["source"],
                section_title=p["section_title"],
                section_path=p["section_path"],
                page_title=p["page_title"],
                domain=p["domain"]
            ): i for i, p in enumerate(section_params)
        }

        results = [[] for _ in range(len(section_params))]
        for future in concurrent.futures.as_completed(future_to_idx):
            idx = future_to_idx[future]
            try:
                results[idx] = future.result()
            except Exception as exc:
                print(f"WARNING: _chunk_text failed for section {idx}: {exc}")

        for sub_chunks in results:
            chunks.extend(sub_chunks)

    return chunks

def _build_summary_chunk(chunks: List[dict], url: str) -> dict:
    """
    Call AI to summarize the full page; return as a web_summary chunk.
    Falls back to a stub summary if AI call fails.
    """
    from ingestion.enrichment.ai_summarizer import summarize_web_page
    from urllib.parse import urlparse

    summary_text = summarize_web_page(chunks, url)
    domain = urlparse(url).netloc

    return {
        "text":   summary_text,
        "tables": [],
        "images": [],
        "metadata": {
            "source":        url,
            "type":          "web_summary",
            "domain":        domain,
            "section_title": "Page Summary",
            "section_path":  "Page Summary",
            "page_title":    "",
        },
    }

def _chunk_text(
    content: str,
    source: str,
    chunk_size: int = 1800,
    overlap: int = 200,
    section_title: str = "",
    section_path: str = "",
    page_title: str = "",
    domain: str = "",
) -> List[dict]:
    """
    Paragraph-aware chunker. Splits on double-newlines first,
    then on sentence boundaries for oversized paragraphs.
    """
    if not domain:
        domain = urlparse(source).netloc

    paragraphs = re.split(r"\n\n+", content)
    chunks = []
    current = ""
    last_chunk_text = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(para) > chunk_size:
            sentences = re.split(r"(?<=[.!?])\s+", para)
            for sent in sentences:
                if len(current) + len(sent) < chunk_size:
                    current += sent + " "
                else:
                    if current.strip():
                        last_chunk_text = current.strip()
                        chunks.append(_make_chunk(
                            last_chunk_text, source, domain,
                            section_title, section_path, page_title
                        ))
                    overlap_seed = last_chunk_text[-overlap:] if last_chunk_text else ""
                    current = overlap_seed + sent + " "
        elif len(current) + len(para) < chunk_size:
            current += para + "\n\n"
        else:
            if current.strip():
                last_chunk_text = current.strip()
                chunks.append(_make_chunk(
                    last_chunk_text, source, domain,
                    section_title, section_path, page_title
                ))
            overlap_seed = last_chunk_text[-overlap:] if last_chunk_text else ""
            current = overlap_seed + para + "\n\n"

    if current.strip():
        chunks.append(_make_chunk(
            current.strip(), source, domain,
            section_title, section_path, page_title
        ))

    return chunks
_chunk_markdown = _chunk_text

def _make_chunk(
    text: str,
    source: str,
    domain: str = "",
    section_title: str = "",
    section_path: str = "",
    page_title: str = "",
) -> dict:
    if not domain:
        domain = urlparse(source).netloc

    meta = {
        "source": source,
        "type":   "web_link",
        "domain": domain,
    }
    if section_title:
        meta["section_title"] = section_title
    if section_path:
        meta["section_path"] = section_path
    if page_title:
        meta["page_title"] = page_title

    return {
        "text":   text,
        "tables": [],
        "images": [],
        "metadata": meta,
    }
