"""Embedder interface: turn text into fixed-length numeric vectors."""

from abc import ABC, abstractmethod


class Embedder(ABC):
    provider: str   # short name, e.g. "hash" or "fastembed"
    model: str      # human-readable model description
    dim: int        # vector length

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts."""

    def fit(self, texts: list[str]) -> None:
        """Optionally learn corpus statistics before indexing (no-op by default)."""

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]
