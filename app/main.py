"""AskDocs API — the application entrypoint.

For now this does the bare minimum: expose a `/health` endpoint so we can
confirm the service starts up and responds. We'll grow this file into the
real RAG API (`/ingest`, `/query`) step by step.
"""

from fastapi import FastAPI

# `app` is the FastAPI application object. uvicorn looks for this name when
# it runs `app.main:app` (module path : variable name).
app = FastAPI(title="AskDocs", version="0.1.0")


@app.get("/health")
def health() -> dict:
    """Liveness check: returns 200 OK when the service is running.

    Later, Kubernetes will call this endpoint to know the app is alive.
    """
    return {"status": "ok", "service": "askdocs"}
