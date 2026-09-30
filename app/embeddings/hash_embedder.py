"""Deterministic, dependency-free embedder (the 'hashing trick').

Tokens (stopwords removed, lightly stemmed) and adjacent-token bigrams are
hashed into a fixed-size vector with TF-IDF weighting, then L2-normalised.
IDF is learned from the corpus at ingest time (``fit``), so words that appear
everywhere count for little and rare, specific words count for a lot.

It needs no downloads and is fully offline and deterministic, which makes it
ideal for tests, CI and fast serverless cold starts. It is a lexical baseline;
fastembed provides true semantic embeddings.
"""

import hashlib
import math
from collections import Counter

from app.core.text import tokenize
from app.embeddings.base import Embedder


class HashEmbedder(Embedder):
    provider = "hash"

    def __init__(self, dim: int = 4096):
        self.dim = dim
        self.model = f"hashing trick + IDF ({dim}-d)"
        self._idf: dict[str, float] = {}
        self._unseen_idf = 1.0

    def fit(self, texts: list[str]) -> None:
        """Learn smoothed inverse document frequencies from the corpus."""
        df: Counter[str] = Counter()
        for text in texts:
            df.update(self._features(text).keys())
        n = len(texts)
        self._idf = {f: math.log((1 + n) / (1 + c)) + 1.0 for f, c in df.items()}
        self._unseen_idf = math.log(1 + n) + 1.0  # unseen features are the rarest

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
            if self._idf:
                weight *= self._idf.get(feature, self._unseen_idf)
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
