"""Deterministic, dependency-free embedder (the 'hashing trick').

Not as semantically strong as a real model, but it needs no downloads and is
fully offline + deterministic — perfect for tests, CI, and air-gapped runs.
Maps tokens into a fixed-dim vector by hashing, then L2-normalizes.
"""

import hashlib
import math
import re

from app.embeddings.base import Embedder


class HashEmbedder(Embedder):
    def __init__(self, dim: int = 384):
        self.dim = dim

    def _vector(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for tok in re.findall(r"[a-z0-9]+", text.lower()):
            h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
            idx = h % self.dim
            sign = 1.0 if (h >> 8) % 2 == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_one(self, text: str) -> list[float]:
        return self._vector(text)
