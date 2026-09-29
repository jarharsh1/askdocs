"""Ingestion pipeline: corpus files -> list of chunk records."""

from app.ingestion.chunker import chunk_text
from app.ingestion.loader import load_documents


def build_chunks(corpus_dir: str, chunk_size: int, overlap: int) -> list[dict]:
    chunks: list[dict] = []
    for doc in load_documents(corpus_dir):
        for i, text in enumerate(chunk_text(doc["text"], chunk_size, overlap)):
            chunks.append(
                {"text": text, "source": doc["source"], "chunk_index": i}
            )
    return chunks
