"""Embeddings package + factory."""

import importlib.util

from app.config import Settings
from app.core.logging import get_logger
from app.embeddings.base import Embedder
from app.embeddings.hash_embedder import HashEmbedder

log = get_logger("askdocs.embeddings")


def _fastembed(settings: Settings) -> Embedder:
    from app.embeddings.fastembed_embedder import FastEmbedEmbedder

    return FastEmbedEmbedder(settings.embedding_model, settings.embedding_dim)


def get_embedder(settings: Settings) -> Embedder:
    provider = settings.embedding_provider.lower()
    if provider == "hash":
        return HashEmbedder(settings.hash_embedding_dim)
    if provider == "fastembed":
        return _fastembed(settings)
    if provider == "auto":
        # Real embeddings when fastembed is installed (containers), otherwise the
        # dependency-free hash embedder (serverless, tests).
        if importlib.util.find_spec("fastembed") is not None:
            try:
                return _fastembed(settings)
            except Exception as exc:  # e.g. model download blocked
                log.warning(
                    "fastembed unavailable; using hash embeddings",
                    extra={"extra_fields": {"error": str(exc)}},
                )
        return HashEmbedder(settings.hash_embedding_dim)
    raise ValueError(f"Unknown embedding provider: {settings.embedding_provider!r}")
