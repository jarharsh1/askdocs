"""Embeddings package + factory."""

from app.config import Settings
from app.embeddings.base import Embedder
from app.embeddings.hash_embedder import HashEmbedder


def get_embedder(settings: Settings) -> Embedder:
    provider = settings.embedding_provider.lower()
    if provider == "hash":
        return HashEmbedder(settings.embedding_dim)
    if provider == "fastembed":
        from app.embeddings.fastembed_embedder import FastEmbedEmbedder

        return FastEmbedEmbedder(settings.embedding_model, settings.embedding_dim)
    raise ValueError(f"Unknown embedding provider: {settings.embedding_provider!r}")
