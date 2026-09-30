# AskDocs — how this service works

AskDocs is a small, production-shaped RAG service that answers questions about a
fixed set of documents and cites the exact section each answer came from.

## Web UI
Open the app's home page to ask questions in the browser. Each answer shows
numbered citations; clicking a citation highlights the source section it came
from. The sidebar lists every document and its sections, and each answer shows
how long retrieval and generation took and how many tokens were used.

## API endpoints
- `GET /health` — liveness check; returns `{"status": "ok"}`.
- `GET /ready` — readiness check; returns 503 until the index has chunks.
- `GET /info` — the active LLM, embedding model, vector store and index size.
- `GET /documents` — every document in the knowledge base with its sections.
- `POST /ingest` — (re)build the index: load the corpus, chunk, embed, and store.
- `POST /query` — body `{"question": "..."}`; returns an answer, ranked sources,
  timings and token counts.
- `GET /metrics` — Prometheus metrics (queries, tokens, latency, LLM fallbacks).
- `GET /docs` — interactive API documentation (Swagger UI).

## How documents are chunked
Each Markdown document is split on its headings, so every chunk is one section
and keeps its section title. Long sections are split further with a small
overlap. Embedding the section title together with its text makes retrieval
more precise.

## Configuration (environment variables, prefix `ASKDOCS_`)
- `EMBEDDING_PROVIDER` — `auto` (fastembed when installed, else hash), `fastembed`
  or `hash`.
- `QDRANT_URL` — set to use a real Qdrant server; unset uses in-process mode.
- `LLM_PROVIDER` — `auto`, `mock`, `groq`, `nim` or `openai`.
- `GROQ_API_KEY` / `NVIDIA_API_KEY` — with `auto`, setting either key switches
  answers to that provider automatically.
- `LLM_MODEL`, `LLM_BASE_URL` — override the provider's default model or endpoint.
- `TOP_K` — how many chunks to retrieve per question.

## Free by default
Out of the box AskDocs needs no API keys and no external services: an
in-process vector store, local embeddings and a keyless extractive answerer.
Each piece switches to its "real" implementation with one environment variable.

## Provider endpoints
- Groq: `https://api.groq.com/openai/v1` (default model `openai/gpt-oss-120b`,
  available on the free tier)
- NVIDIA NIM: `https://integrate.api.nvidia.com/v1` (default model
  `nvidia/llama-3.1-nemotron-70b-instruct`)
Both are OpenAI-compatible, so the same code works with either.
