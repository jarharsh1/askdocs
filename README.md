# AskDocs

**Ask natural-language questions about your documents and get accurate, source-cited answers.**

AskDocs is a production-grade **RAG** (Retrieval-Augmented Generation) service:
you give it documents, and it answers questions using *only* what's in those
documents — quoting its sources so answers are grounded and trustworthy.

This repo is also a hands-on **LLMOps** learning project: we build the app and
take it all the way to a real deployment — Docker, Kubernetes, CI/CD, and
observability — one step at a time.

---

## How it works (the 10-second version)

```
Your question ──► find the most relevant chunks of your docs ──► an LLM writes
                  (retrieval)                                     a grounded,
                                                                  cited answer
                                                                  (generation)
```

- **Embeddings** turn text into numbers (vectors) so we can measure "similarity".
- **Qdrant** (a vector database) stores those vectors and finds the closest matches.
- **The LLM** (Groq or NVIDIA NIM) writes the final answer from the retrieved text.

---

## Planned project structure

> This is a **rough map** — folders will appear as we build each part.
> Nothing here is final yet.

```text
askdocs/
├── README.md                 # you are here — the project map
├── pyproject.toml            # Python dependencies & project metadata
├── .env.example              # sample configuration (safe to commit — no real secrets)
├── .gitignore                # files git should ignore
├── Makefile                  # short commands for common tasks
│
├── app/                      # ── the application code ──
│   ├── main.py               # FastAPI entrypoint (starts the web server)
│   ├── config.py             # settings loaded from environment variables
│   ├── api/                  # HTTP endpoints  (/query, /ingest, /health ...)
│   ├── rag/                  # the RAG brain
│   │   ├── embeddings.py     #   text ─► vectors
│   │   ├── vectorstore.py    #   talks to Qdrant
│   │   ├── retriever.py      #   finds the most relevant chunks
│   │   └── generator.py      #   asks the LLM to write the answer
│   ├── llm/                  # LLM provider adapters (Groq / NVIDIA NIM)
│   └── core/                 # logging, metrics, health checks
│
├── data/
│   └── corpus/               # the documents AskDocs will answer from
│
├── tests/                    # automated tests
│
├── docker/
│   └── Dockerfile            # recipe to package the app into a container
├── docker-compose.yml        # run the app + Qdrant together locally
│
├── deploy/
│   ├── k8s/                  # Kubernetes manifests (raw YAML)
│   └── helm/                 # Helm chart (packaged, configurable K8s)
│
└── .github/
    └── workflows/            # CI/CD pipelines (build, test, ship automatically)
```

---

## Roadmap

- [x] **0. Orientation** — what LLMOps & RAG are
- [x] **1. Project home** — repo created
- [ ] **2. The app** — a tiny RAG Q&A API
- [ ] **3. Config & secrets** — wire in Groq / NIM safely
- [ ] **4. Containers** — Dockerfile
- [ ] **5. Local run** — docker-compose (app + Qdrant)
- [ ] **6. Observability** — health checks, metrics, logs
- [ ] **7. CI/CD** — GitHub Actions → image on ghcr.io
- [ ] **8. Orchestration** — Kubernetes + Helm
- [ ] **9. Deploy** — a live public URL
- [ ] **10. Recap** — the full LLMOps picture

---

## Tech stack

| Concern      | Choice                                  |
|--------------|-----------------------------------------|
| API          | FastAPI (Python)                        |
| Embeddings   | fastembed (local, free, no API key)     |
| Vector DB    | Qdrant                                   |
| LLM          | Groq / NVIDIA NIM (free API tiers)      |
| Packaging    | Docker                                   |
| Orchestration| Kubernetes + Helm                        |
| CI/CD        | GitHub Actions                           |
