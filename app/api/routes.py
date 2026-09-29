"""API routes. The service is stored on app.state and shared across requests."""

from fastapi import APIRouter, Request

from app.api.schemas import IngestResponse, QueryRequest, QueryResponse

router = APIRouter()


@router.get("/health", tags=["ops"])
def health() -> dict:
    """Liveness: is the process up? (Used by Kubernetes livenessProbe.)"""
    return {"status": "ok", "service": "askdocs"}


@router.get("/ready", tags=["ops"])
def ready(request: Request) -> dict:
    """Readiness: is the app ready to serve? (Used by readinessProbe.)"""
    service = request.app.state.service
    try:
        return {"status": "ready", "indexed_chunks": service.store.count()}
    except Exception as exc:  # pragma: no cover - defensive
        return {"status": "not_ready", "error": str(exc)}


@router.post("/ingest", response_model=IngestResponse, tags=["rag"])
def ingest(request: Request) -> dict:
    """(Re)build the index from the corpus."""
    return request.app.state.service.ingest()


@router.post("/query", response_model=QueryResponse, tags=["rag"])
def query(req: QueryRequest, request: Request) -> dict:
    """Answer a question using only the indexed documents, with sources."""
    return request.app.state.service.answer(req.question, req.top_k)
