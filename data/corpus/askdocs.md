# AskDocs — how this service works

AskDocs is a small, production-shaped RAG service that answers questions about a
fixed set of documents, with citations.

## API endpoints
- `GET /health` — liveness check; returns `{"status": "ok"}`.
- `GET /ready` — readiness check; reports how many chunks are indexed.
- `POST /ingest` — (re)build the index: load the corpus, chunk, embed, and store.
- `POST /query` — body `{"question": "..."}`; returns an answer plus its sources.
- `GET /metrics` — Prometheus metrics (queries, ingested chunks, tokens, latency).
- `GET /docs` — interactive API documentation (Swagger UI).

## Configuration (environment variables, prefix `ASKDOCS_`)
- `EMBEDDING_PROVIDER` — `fastembed` (real, local) or `hash` (offline/tests).
- `QDRANT_URL` — set to use a real Qdrant server; unset uses in-process mode.
- `LLM_PROVIDER` — `mock` (keyless) or `openai` (Groq / NVIDIA NIM).
- `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` — for the real LLM provider.
- `TOP_K` — how many chunks to retrieve per question.

## Free by default
Out of the box AskDocs runs with no API keys and no external services: an
in-process vector store, local embeddings, and a mock generator. Switch each
piece to its "real" implementation with one environment variable.

## Provider endpoints
- Groq: `https://api.groq.com/openai/v1`
- NVIDIA NIM: `https://integrate.api.nvidia.com/v1`
Both are OpenAI-compatible, so the same code works with either.
