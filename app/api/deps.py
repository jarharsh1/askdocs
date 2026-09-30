"""Shared FastAPI dependencies.

The service is built lazily on first use (not only at startup) so the app also
works on serverless platforms, where ASGI startup events may never run.
"""

import threading

from fastapi import FastAPI, Request

from app.config import get_settings
from app.service import AskDocsService

_lock = threading.Lock()


def get_service(app: FastAPI) -> AskDocsService:
    service = getattr(app.state, "service", None)
    if service is None:
        with _lock:
            service = getattr(app.state, "service", None)
            if service is None:
                service = AskDocsService(get_settings())
                service.ensure_index()
                app.state.service = service
    return service


def service_dependency(request: Request) -> AskDocsService:
    return get_service(request.app)
