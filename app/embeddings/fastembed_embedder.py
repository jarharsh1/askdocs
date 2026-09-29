"""Real local embeddings via fastembed (CPU, no API key).

Downloads a small ONNX model once, then embeds fully offline. This is the
default provider for real semantic search.
"""

from app.embeddings.base import Embedder


class FastEmbedEmbedder(Embedder):
    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5", dim: int = 384):
        from fastembed import TextEmbedding  # lazy import — only when used

        self.dim = dim
        self.model_name = model_name
        self._model = TextEmbedding(model_name=model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self._model.embed(list(texts))]

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]
