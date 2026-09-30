"""AskDocs — application entrypoint.

Serves the JSON API, Prometheus /metrics and (when present) the web UI in
public/. The RAG service is built lazily, so the same app runs under uvicorn,
in Docker/Kubernetes, and as a Vercel serverless function.
"""

import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app import __version__
from app.api.deps import get_service
from app.api.routes import router
from app.config import PROJECT_ROOT, get_settings
from app.core.logging import configure_logging, get_logger

settings = get_settings()
configure_logging(settings.log_level)
log = get_logger("askdocs")

PUBLIC_DIR = PROJECT_ROOT / "public"


def _warm_up(app: FastAPI) -> None:
    try:
        service = get_service(app)
        log.info("startup", extra={"extra_fields": service.info()})
    except Exception:
        log.exception("warm-up failed; will retry on the first request")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Build the index in the background: /health (liveness) answers immediately,
    # even while a model downloads; /ready (readiness) turns 200 once it's done.
    app.state.warmup = threading.Thread(target=_warm_up, args=(app,), daemon=True)
    app.state.warmup.start()
    yield
    log.info("shutdown")


app = FastAPI(
    title="AskDocs",
    version=__version__,
    description="Ask questions about your documents and get source-cited answers (RAG).",
    lifespan=lifespan,
)
app.include_router(router)


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    """Prometheus metrics (an explicit route, so it works next to the UI mount)."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


if PUBLIC_DIR.is_dir():
    # The web UI. Mounted last so every API route above takes precedence.
    app.mount("/", StaticFiles(directory=PUBLIC_DIR, html=True), name="ui")
