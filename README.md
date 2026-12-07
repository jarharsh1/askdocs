![cover](docs/cover.png)

# AskDocs

**Ask natural-language questions about your documents and get accurate, source-cited answers.**

![AskDocs web UI: a cited answer with its source sections](docs/screenshot.png)

AskDocs is a small but production-shaped **RAG** (Retrieval-Augmented Generation)
service with a web UI. You give it documents; it answers questions using *only*
what's in them and cites the exact section each claim came from. It doubles as a
hands-on **LLMOps** reference: containerized, orchestrated, observable,
evaluated, shipped by CI/CD, and deployable to Vercel for free.

> **Free by default:** no API keys and no external services. Add a free Groq or
> NVIDIA NIM key to switch from extracted answers to LLM-generated ones.

---

## Deploy to Vercel (free)

1. Sign in at [vercel.com](https://vercel.com/signup) with GitHub (the Hobby plan is free).
2. **Add New → Project** → import **askdocs** → **Deploy**. Nothing to configure:
   `vercel.json` sets everything up.
3. *Optional, for generated answers:* **Settings → Environment Variables** → add
   `GROQ_API_KEY` ([get a free key](https://console.groq.com/keys)) → **Redeploy**.

After that, every push to `main` redeploys production and every pull request gets
its own preview URL.

On Vercel, the UI in `public/` is served from the CDN, and the FastAPI app runs as a
Python serverless function (`api/index.py`). Each new instance builds its in-memory
index from the bundled corpus on its first request, in well under a second.

---

## How it works

```
INGESTION (at startup):  data/corpus ─► split by heading ─► embed ─► store in Qdrant
QUERY (each question):   question ─► embed ─► nearest sections ─► answer with [n] citations
```

| Concern       | Choice |
|---------------|--------|
| UI            | Plain HTML/CSS/JS in `public/` (no build step) |
| API           | FastAPI |
| Chunking      | One chunk per Markdown section (long sections split with overlap) |
| Embeddings    | `hash` (TF-IDF hashing, zero dependencies) or `fastembed` (semantic); `auto` picks |
| Vector DB     | Qdrant, in-process or server |
| Answers       | Keyless extractive, or Groq / NVIDIA NIM through one OpenAI-compatible client |
| Resilience    | If the LLM fails or is rate-limited, falls back to an extractive answer + warning |
| Quality       | Retrieval eval set, gated in CI |
| Packaging     | Docker (multi-stage, non-root) |
| Orchestration | Kubernetes + Helm |
| Serverless    | Vercel |
| CI/CD         | GitHub Actions: lint, tests + eval, bundle-size budget, image on ghcr.io |
| Observability | JSON logs, Prometheus `/metrics`, `/health` + `/ready` |

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload        # open http://localhost:8000
```

With Docker (app + Qdrant server + real `fastembed` embeddings):

```bash
docker compose up --build            # open http://localhost:8000
```

## Using a real LLM

Set one key and `auto` mode picks it up. No other change is needed.

| Provider   | Env var          | Default model                              | Free key |
|------------|------------------|--------------------------------------------|----------|
| Groq       | `GROQ_API_KEY`   | `openai/gpt-oss-120b`                      | [console.groq.com/keys](https://console.groq.com/keys) |
| NVIDIA NIM | `NVIDIA_API_KEY` | `nvidia/llama-3.1-nemotron-70b-instruct`   | [build.nvidia.com](https://build.nvidia.com) |

Override the model with `ASKDOCS_LLM_MODEL`. Keys stay on the server; `/info`
only reports which provider and model are active. See `.env.example` for every
setting.

## Deploy to Kubernetes

```bash
kubectl apply -k deploy/k8s          # raw manifests
# or
helm upgrade --install askdocs deploy/helm/askdocs -n askdocs --create-namespace
```

## Endpoints

| Method | Path         | Purpose |
|--------|--------------|---------|
| GET    | `/`          | Web UI |
| GET    | `/health`    | Liveness (Kubernetes livenessProbe) |
| GET    | `/ready`     | Readiness; 503 until the index is built |
| GET    | `/info`      | Active LLM, embeddings, vector store, index size |
| GET    | `/documents` | Documents in the knowledge base with their sections |
| POST   | `/ingest`    | Rebuild the index from the corpus |
| POST   | `/query`     | `{"question": "..."}` → answer, ranked sources, timings, tokens |
| GET    | `/metrics`   | Prometheus metrics |
| GET    | `/docs`      | Swagger UI |

## Quality: the eval set

`data/eval/retrieval.jsonl` holds paraphrased questions together with the section
that answers each one. `tests/test_eval.py` runs them in CI and fails if retrieval
gets worse. With the dependency-free hash embeddings, the right document is
ranked first for 94% of questions, and the right section is in the top 4 for 94%.

## Project layout

```
public/          web UI (index.html, styles.css, app.js)
api/index.py     Vercel serverless entrypoint
app/
├── api/         HTTP endpoints + schemas
├── ingestion/   load + split documents by section
├── embeddings/  text → vectors (hash / fastembed)
├── vectorstore/ Qdrant client (store + search)
├── retrieval/   find the relevant sections for a question
├── llm/         answers: extractive, Groq, NVIDIA NIM
├── core/        logging, metrics, text utilities
├── config.py    settings from the environment
├── service.py   orchestrator (ingest + answer)
└── main.py      FastAPI app
data/corpus/     the knowledge base (Markdown)
data/eval/       retrieval evaluation set
deploy/          Kubernetes manifests + Helm chart
docker/          Dockerfile
tests/           API, RAG, UI, deployment and eval tests
vercel.json      Vercel routing + function config
```

## Development

```bash
make test          # tests, including the retrieval eval
make lint          # ruff
make run           # API + UI on http://localhost:8000
make bundle-size   # serverless bundle size (Vercel limit: 250 MB)
```
