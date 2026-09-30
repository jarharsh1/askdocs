"""Deterministic, dependency-free embedder (the 'hashing trick').

Tokens (stopwords removed, lightly stemmed) and adjacent-token bigrams are
hashed into a fixed-size vector with sublinear term weighting, then
L2-normalised. It needs no downloads and is fully offline and deterministic,
which makes it ideal for tests, CI and fast serverless cold starts. It is a
lexical baseline; fastembed provides true semantic embeddings.
"""

import hashlib
import math
from collections import Counter

from app.core.text import tokenize
from app.embeddings.base import Embedder


class HashEmbedder(Embedder):
    provider = "hash"

    def __init__(self, dim: int = 1024):
        self.dim = dim
        self.model = f"hashing trick ({dim}-d)"

    @staticmethod
    def _features(text: str) -> dict[str, float]:
        tokens = tokenize(text)
        weights = {t: 1.0 + math.log(n) for t, n in Counter(tokens).items()}
        bigrams = Counter(f"{a}_{b}" for a, b in zip(tokens, tokens[1:]))
        weights.update({g: 0.5 * (1.0 + math.log(n)) for g, n in bigrams.items()})
        return weights

    def _vector(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for feature, weight in self._features(text).items():
            h = int.from_bytes(hashlib.blake2b(feature.encode(), digest_size=8).digest(), "big")
            vec[h % self.dim] += weight if (h >> 32) & 1 else -weight
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:  # no usable tokens (e.g. only stopwords): stable unit vector
            vec[0], norm = 1.0, 1.0
        return [v / norm for v in vec]

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_one(self, text: str) -> list[float]:
        return self._vector(text)
