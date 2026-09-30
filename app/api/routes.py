"""API routes. The service is shared across requests via a lazy dependency."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.api.deps import get_service, service_dependency
from app.api.schemas import (
    DocumentsResponse,
    IngestResponse,
    InfoResponse,
    QueryRequest,
    QueryResponse,
)
from app.service import AskDocsService

router = APIRouter()
Service = Annotated[AskDocsService, Depends(service_dependency)]


@router.get("/health", tags=["ops"])
def health() -> dict:
    """Liveness: is the process up? (Kubernetes livenessProbe.) Never does heavy work."""
    return {"status": "ok", "service": "askdocs"}


@router.get("/ready", tags=["ops"])
def ready(request: Request):
    """Readiness: can we answer questions? (Kubernetes readinessProbe.)
    Returns 503 immediately while the startup warm-up is still running."""
    warmup = getattr(request.app.state, "warmup", None)
    if warmup is not None and warmup.is_alive():
        return JSONResponse(status_code=503, content={"status": "warming_up"})
    try:
        chunks = get_service(request.app).store.count()
    except Exception as exc:  # pragma: no cover - defensive
        return JSONResponse(status_code=503, content={"status": "not_ready", "error": str(exc)})
    if chunks == 0:
        return JSONResponse(status_code=503, content={"status": "not_ready", "indexed_chunks": 0})
    return {"status": "ready", "indexed_chunks": chunks}


@router.get("/info", response_model=InfoResponse, tags=["ops"])
def info(service: Service) -> dict:
    """Which providers are active and how big the index is (no secrets)."""
    return service.info()


@router.get("/documents", response_model=DocumentsResponse, tags=["rag"])
def documents(service: Service) -> dict:
    """The knowledge base: every document with its sections."""
    return {"documents": service.documents()}


@router.post("/ingest", response_model=IngestResponse, tags=["rag"])
def ingest(service: Service) -> dict:
    """(Re)build the index from the corpus."""
    return service.ingest()


@router.post("/query", response_model=QueryResponse, tags=["rag"])
def query(req: QueryRequest, service: Service) -> dict:
    """Answer a question using only the indexed documents, with cited sources."""
    return service.answer(req.question, req.top_k)
