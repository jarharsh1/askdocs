"""AskDocs API — application entrypoint.

Wires the service into FastAPI, exposes the routes and Prometheus /metrics,
and auto-ingests the corpus on startup if the index is empty.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from prometheus_client import make_asgi_app

from app.api.routes import router
from app.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.service import AskDocsService

settings = get_settings()
configure_logging(settings.log_level)
log = get_logger("askdocs")


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("startup", extra={"extra_fields": {
        "embedding_provider": settings.embedding_provider,
        "llm_provider": settings.llm_provider,
    }})
    app.state.service = AskDocsService(settings)
    try:
        if app.state.service.store.count() == 0:
            app.state.service.ingest()
    except Exception as exc:  # pragma: no cover - defensive
        log.error("startup ingest failed", extra={"extra_fields": {"error": str(exc)}})
    yield
    log.info("shutdown")


app = FastAPI(title="AskDocs", version="0.1.0", lifespan=lifespan)
app.include_router(router)
app.mount("/metrics", make_asgi_app())


@app.get("/", tags=["ops"])
def root() -> dict:
    return {"service": "askdocs", "docs": "/docs", "health": "/health"}
