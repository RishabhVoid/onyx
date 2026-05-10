# Onyx

**Multi-source AI knowledge base with advanced hybrid RAG**

Ask questions across your documents, codebases, websites, and structured data — and get cited, streamed answers powered by a full retrieval pipeline built from scratch.

---

## Hackathon

Built for the **CGC Mohali Hackathon**.
Finished **Top 15 overall** and won a **Top 5 Google Innovations Category**.

---

## What is Onyx

Onyx lets you create project-scoped knowledge bases by ingesting any combination of sources — PDFs, DOCX files, GitHub repositories, web pages, CSV, JSON, and SQL. Once ingested, you chat with your data through a streaming UI that returns answers grounded in specific document chunks, with citations.

The core engineering is in the retrieval pipeline: Onyx doesn't just do naive vector search. It runs hybrid dense + sparse retrieval, fuses results with RRF, expands queries with HyDE and multi-query techniques, and reranks with an LLM before generation.

---

## RAG Pipeline

### 1. Multi-Source Ingestion

Each source type has a dedicated handler with format-specific extraction logic:

| Source | Handler |
|--------|---------|
| PDF | PyMuPDF — text extraction with multi-method fallback (rawdict → blocks → words), table extraction as pipe-delimited rows |
| DOCX | python-docx — paragraphs + tables serialised to text |
| GitHub repos | PyGitHub API tree traversal — no cloning, parallel file fetch, filtered by configurable extension sets (code, docs, skip binaries) |
| Web links | requests + BeautifulSoup primary; crawl4ai JS-rendered fallback; bot-block detection with known blocklist |
| CSV / JSON / SQL | Structured data handlers with schema-aware chunking |
| Plain text | Paragraph-boundary splitting |

---

### 2. Intelligent Chunking

Two chunking strategies are selected based on content type:

**Semantic Chunker** (prose, docs, web content)
- Embeds sentences using OpenAI embeddings
- Groups sentences by cosine similarity — adjacent sentences that are semantically close stay in the same chunk
- Falls back to paragraph boundaries for coarse splits
- Combines short fragments under 300 chars into the previous chunk

**Code-Aware Chunker** (GitHub source files)
- Splits at function, class, and method boundaries rather than character count
- Preserves logical units so retrieval returns complete, self-contained code blocks
- Falls back to line-based splitting for languages without clear boundary markers

Chunk size: max 1500 chars, new chunk after 1200, combine under 300.

---

### 3. AI Enrichment

Raw chunks are enriched with GPT-4o before storage to make them semantically richer for retrieval:

- **Tables and images** — GPT-4o receives the surrounding text plus table/image data and generates a plain-English summary. The summary is stored alongside the raw content so both are searchable.
- **Code chunks** — GPT-4o generates a natural-language explanation of what the function or class does. This bridges the vocabulary gap between code identifiers and natural-language queries.
- **Web pages** — A 2–4 sentence page-level summary chunk is injected at ingestion time, giving the retriever a high-level anchor for the page's content.

Enrichment runs in parallel across chunks using a thread pool, with the original chunk order preserved.

---

### 4. Vector Storage

Embeddings are generated with **OpenAI `text-embedding-3-small`** (1536 dimensions) and stored in **MongoDB**.

- Cosine similarity computed in Python — no Atlas Vector Search or self-hosted vector DB required
- Bulk upsert in batches of 2048 (OpenAI batch limit)
- Content-hash stable chunk IDs for deduplication across re-ingestions
- Pluggable backend: **Pinecone** store available as a drop-in replacement (`ingestion/storage/pinecone_store.py`)

---

### 5. Hybrid Retrieval

At query time, Onyx runs two independent retrieval passes and fuses them:

```
Query
  ├── Dense:  embed query → cosine similarity vs. all stored embeddings
  └── Sparse: BM25 TF-IDF over raw chunk text (rank_bm25)
                       ↓
            Reciprocal Rank Fusion (RRF)
                       ↓
              Unified ranked candidate list
```

**Dense retrieval** captures semantic similarity — it finds chunks that mean the same thing even with different words.

**Sparse retrieval (BM25)** captures lexical overlap — it finds chunks with exact keyword matches that dense search can miss.

**RRF fusion** combines both ranked lists without needing score normalisation. Each chunk's fused score is `1/(k + rank_dense) + 1/(k + rank_sparse)`, where k=60. This is robust to score distribution differences between dense and sparse.

---

### 6. Query Expansion

Before retrieval, the query is expanded to increase recall:

**HyDE — Hypothetical Document Embeddings**
GPT generates a hypothetical answer paragraph for the query. That paragraph is embedded and used as the search vector instead of the raw query. This bridges the vocabulary gap between short, terse queries and long, detailed document chunks — the hypothetical answer "looks like" a chunk, so cosine similarity is more meaningful.

**Multi-Query Expansion**
GPT rephrases the original query into 2–3 alternative formulations. Each phrasing is retrieved independently and the results are merged before RRF fusion. This increases recall for queries that could be expressed multiple ways.

Both techniques run in parallel and their candidate sets are combined before the fusion step.

---

### 7. LLM Reranking

After RRF fusion, the top candidates are passed to a **GPT-4o-mini listwise reranker**:

1. Each candidate chunk is serialised with an index number and truncated to 400 chars
2. GPT-4o-mini receives all candidates and the query, and returns a JSON array of indices in relevance order
3. Scores are assigned by rank position (rank 1 = 1.0, rank N = 0.0)
4. The reranked list replaces the RRF scores for the final context window

Using GPT-4o-mini keeps reranking costs minimal while still applying cross-chunk reasoning that single-score similarity can't do.

---

### 8. Generation

**Query Reformulation**
When chat history is present, a preliminary LLM call reformulates the user's latest message into a standalone question — stripping references like "it", "that", "the one above" — before the reformulated query enters retrieval. Uses the last 30 turns of history.

**Streaming**
Responses stream token-by-token via Server-Sent Events (`/answer/stream`). The frontend renders incrementally with LaTeX math support and chart visualisation via Recharts.

**Citations**
Retrieved chunks are numbered [1]–[N] in the context window. The LLM is instructed to cite by number; citations are passed back alongside the answer for UI rendering.

**Cost Tracking**
Prompt and completion tokens are counted per request. USD cost is computed at GPT-4o-mini rates and accumulated per project in MongoDB.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        INGESTION                            │
│                                                             │
│  PDF  DOCX  GitHub  Web  CSV/JSON/SQL  TXT                  │
│    │    │     │      │       │          │                   │
│    └────┴─────┴──────┴───────┴──────────┘                   │
│                        │                                    │
│               Source Handlers                               │
│                        │                                    │
│         ┌──────────────┴──────────────┐                     │
│         │                            │                      │
│   Semantic Chunker           Code-Aware Chunker             │
│         │                            │                      │
│         └──────────────┬─────────────┘                      │
│                        │                                    │
│               AI Enrichment (GPT-4o)                        │
│                        │                                    │
│            MongoDB  (embeddings + text)                     │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                       RETRIEVAL                             │
│                                                             │
│  User Query                                                 │
│      │                                                      │
│  Query Expansion (HyDE + Multi-Query)                       │
│      │                                                      │
│  ┌───┴────────────────────┐                                 │
│  │                        │                                 │
│  Dense Retrieval        BM25 Sparse Retrieval               │
│  (cosine similarity)    (TF-IDF)                            │
│  │                        │                                 │
│  └───────────┬────────────┘                                 │
│              │                                              │
│         RRF Fusion                                          │
│              │                                              │
│      GPT-4o-mini Reranker                                   │
│              │                                              │
│         Top-K Chunks                                        │
└──────────────┬──────────────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────────────┐
│                      GENERATION                             │
│                                                             │
│  Chat History → Query Reformulation                         │
│  Context Window Assembly (cited chunks)                     │
│  GPT-4o-mini → Streaming SSE Response                       │
│  Token + Cost Tracking                                      │
└─────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI, Uvicorn |
| Frontend | Next.js, React, TypeScript, Tailwind CSS, Recharts |
| Mobile | Flutter (Android) |
| Vector Store | MongoDB (cosine similarity in Python) / Pinecone (optional) |
| Embeddings | OpenAI `text-embedding-3-small` |
| LLM | OpenAI GPT-4o (enrichment), GPT-4o-mini (answer, reranking) |
| Ingestion libs | PyMuPDF, python-docx, PyGitHub, BeautifulSoup4, crawl4ai, rank-bm25 |

---

## Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- MongoDB running locally (or a connection string)
- OpenAI API key

### Backend

```bash
cd onyx-backend
pip install -r requirements.txt
cp .env.example .env   # fill in your keys
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd onyx-frontend
npm install
npm run dev            # runs on http://localhost:3000
```

### Android App

```bash
cd onyx_android_app
cp .env.example .env   # set API_URL to your backend
flutter run
```

### Environment Variables

See `onyx-backend/.env.example` for all configuration. The only required variable is `OPENAI_API_KEY`. MongoDB defaults to `localhost:27017`. GitHub token and n8n webhook are optional.
