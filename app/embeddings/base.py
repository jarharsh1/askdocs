"""Embedder interface: turn text into fixed-length numeric vectors."""

from abc import ABC, abstractmethod


class Embedder(ABC):
    dim: int

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts."""

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]
