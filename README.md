# AskDocs

**Ask natural-language questions about your documents and get accurate, source-cited answers.**

AskDocs is a small but production-shaped **RAG** (Retrieval-Augmented Generation)
service. You give it documents; it answers questions using *only* what's in them,
citing its sources. It's also a hands-on **LLMOps** reference: containerized,
orchestrated, observable, and CI/CD-ready.

> **Free by default:** runs with **no API keys and no external services** —
> in-process vector store, local embeddings option, and a mock generator. Flip
> each piece to its "real" implementation with one environment variable.

---

## How it works

```
INGESTION (once):   data/corpus ─► chunk ─► embed ─► store in Qdrant
QUERY (each ask):   question ─► embed ─► search Qdrant ─► LLM writes a cited answer
```

| Concern       | Choice                                               |
|---------------|------------------------------------------------------|
| API           | FastAPI                                              |
| Embeddings    | `fastembed` (local, no key) or `hash` (offline/tests) |
| Vector DB     | Qdrant (in-process or server)                       |
| LLM           | `mock` (keyless) or OpenAI-compatible **Groq / NVIDIA NIM** |
| Packaging     | Docker (multi-stage, non-root)                      |
| Orchestration | Kubernetes + Helm                                   |
| CI/CD         | GitHub Actions → image on ghcr.io                   |
| Observability | JSON logs, Prometheus `/metrics`, `/health` + `/ready` |

---

## Quickstart (local, no keys)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# run it
uvicorn app.main:app --reload      # auto-ingests the corpus on startup

# in another terminal
curl localhost:8000/health
curl -X POST localhost:8000/query -H 'content-type: application/json' \
     -d '{"question":"What are Kubernetes health probes?"}'
```

Interactive docs: <http://localhost:8000/docs>

## Run with Docker (app + Qdrant)

```bash
docker compose up --build
curl localhost:8000/query -X POST -H 'content-type: application/json' \
     -d '{"question":"How does CI/CD work?"}'
```

## Deploy to Kubernetes

```bash
kubectl apply -k deploy/k8s          # raw manifests
# or
helm upgrade --install askdocs deploy/helm/askdocs -n askdocs --create-namespace
```

---

## Endpoints

| Method | Path       | Purpose                                  |
|--------|------------|------------------------------------------|
| GET    | `/health`  | liveness (used by K8s livenessProbe)     |
| GET    | `/ready`   | readiness + indexed chunk count          |
| POST   | `/ingest`  | (re)build the index from the corpus      |
| POST   | `/query`   | `{"question": "..."}` → answer + sources |
| GET    | `/metrics` | Prometheus metrics                       |
| GET    | `/docs`    | Swagger UI                               |

## Using a real LLM (Groq / NVIDIA NIM)

Both are OpenAI-compatible — only the URL, model, and key change:

```bash
export ASKDOCS_LLM_PROVIDER=openai
# Groq
export ASKDOCS_LLM_BASE_URL=https://api.groq.com/openai/v1
export ASKDOCS_LLM_MODEL=llama-3.3-70b-versatile
export ASKDOCS_LLM_API_KEY=your-groq-key
```

See `.env.example` for all settings.

---

## Project layout

```
app/
├── api/          HTTP endpoints (/health, /ready, /ingest, /query)
├── ingestion/    load + chunk documents
├── embeddings/   text → vectors (fastembed / hash)
├── vectorstore/  Qdrant client (store + search)
├── retrieval/    find relevant chunks for a question
├── llm/          answer generation (mock / Groq / NIM)
├── core/         logging + metrics
├── config.py     settings from environment
├── service.py    orchestrator (ingest + answer)
└── main.py       FastAPI entrypoint
data/corpus/      the knowledge base
deploy/k8s/       Kubernetes manifests
deploy/helm/      Helm chart
docker/           Dockerfile
tests/            end-to-end tests
```

## Development

```bash
make test     # run tests
make lint     # ruff
make run      # local server
```
