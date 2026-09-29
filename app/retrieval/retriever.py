"""Semantic retrieval: embed the question, then search the vector store.

Reuses the embedder (text -> vector) and the vector store (nearest search) —
the same building blocks used during ingestion.
"""

from app.embeddings.base import Embedder
from app.vectorstore.qdrant_store import VectorStore


class Retriever:
    def __init__(self, embedder: Embedder, store: VectorStore, top_k: int):
        self.embedder = embedder
        self.store = store
        self.top_k = top_k

    def retrieve(self, question: str, top_k: int | None = None) -> list[dict]:
        query_vector = self.embedder.embed_one(question)
        return self.store.search(query_vector, top_k or self.top_k)
