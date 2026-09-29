"""Thin wrapper around Qdrant — stores vectors and searches them.

Works two ways with the *same code*:
- in-process mode (``qdrant_location=":memory:"`` or a path) — no server needed
- server mode (set ``qdrant_url``) — a real Qdrant container / cloud cluster
"""

import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.config import Settings


class VectorStore:
    def __init__(self, settings: Settings, dim: int):
        self.collection = settings.collection_name
        self.dim = dim
        if settings.qdrant_url:
            self.client = QdrantClient(
                url=settings.qdrant_url, api_key=settings.qdrant_api_key
            )
        else:
            self.client = QdrantClient(location=settings.qdrant_location)
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        names = [c.name for c in self.client.get_collections().collections]
        if self.collection not in names:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE),
            )

    def count(self) -> int:
        return self.client.count(self.collection).count

    def clear(self) -> None:
        self.client.delete_collection(self.collection)
        self._ensure_collection()

    def upsert(self, vectors: list[list[float]], payloads: list[dict]) -> None:
        points = [
            PointStruct(id=str(uuid.uuid4()), vector=vec, payload=pl)
            for vec, pl in zip(vectors, payloads)
        ]
        self.client.upsert(collection_name=self.collection, points=points)

    def search(self, query_vector: list[float], top_k: int) -> list[dict]:
        response = self.client.query_points(
            collection_name=self.collection, query=query_vector, limit=top_k
        )
        return [{"score": h.score, **(h.payload or {})} for h in response.points]
