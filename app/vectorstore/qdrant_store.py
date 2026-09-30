"""Thin, thread-safe wrapper around Qdrant — stores vectors and searches them.

Works two ways with the *same code*:
- in-process mode (``qdrant_location=":memory:"`` or a path) — no server needed
- server mode (set ``qdrant_url``) — a real Qdrant container / cloud cluster
"""

import math
import threading
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.config import Settings
from app.core.logging import get_logger

log = get_logger("askdocs.vectorstore")


class VectorStore:
    def __init__(self, settings: Settings, dim: int):
        self.collection = settings.collection_name
        self.dim = dim
        self._lock = threading.RLock()
        if settings.qdrant_url:
            self.mode = "server"
            self.client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
        else:
            self.mode = "in-memory" if settings.qdrant_location == ":memory:" else "local"
            self.client = QdrantClient(location=settings.qdrant_location)
        self._ensure_collection()

    def _create(self) -> None:
        self.client.create_collection(
            collection_name=self.collection,
            vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE),
        )

    def _ensure_collection(self) -> None:
        with self._lock:
            if not self.client.collection_exists(self.collection):
                self._create()
                return
            try:
                size = self.client.get_collection(self.collection).config.params.vectors.size
            except Exception:  # pragma: no cover - unusual collection config
                return
            if size != self.dim:  # e.g. switched embedding provider
                log.warning(
                    "vector size changed; recreating collection",
                    extra={"extra_fields": {"old": size, "new": self.dim}},
                )
                self.client.delete_collection(self.collection)
                self._create()

    def count(self) -> int:
        with self._lock:
            return self.client.count(self.collection).count

    def replace_all(self, vectors: list[list[float]], payloads: list[dict]) -> None:
        """Atomically swap the whole index for a new set of points."""
        points = [
            PointStruct(id=str(uuid.uuid4()), vector=vec, payload=payload)
            for vec, payload in zip(vectors, payloads)
        ]
        with self._lock:
            self.client.delete_collection(self.collection)
            self._create()
            if points:
                self.client.upsert(collection_name=self.collection, points=points)

    def search(self, query_vector: list[float], top_k: int) -> list[dict]:
        with self._lock:
            response = self.client.query_points(
                collection_name=self.collection,
                query=query_vector,
                limit=top_k,
                with_payload=True,
            )
        return [
            {"score": h.score if math.isfinite(h.score) else 0.0, **(h.payload or {})}
            for h in response.points
        ]
