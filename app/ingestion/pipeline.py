"""Ingestion pipeline: corpus documents -> section-aware chunk records."""

from app.ingestion.chunker import chunk_document


def build_chunks(docs: list[dict], chunk_size: int, overlap: int) -> list[dict]:
    chunks: list[dict] = []
    for doc in docs:
        chunks.extend(chunk_document(doc, chunk_size, overlap))
    return chunks


def summarize_documents(docs: list[dict], chunks: list[dict]) -> list[dict]:
    """A per-document overview (used by the UI's knowledge-base panel)."""
    summary = []
    for doc in docs:
        own = [c for c in chunks if c["source"] == doc["source"]]
        summary.append(
            {
                "source": doc["source"],
                "title": doc["title"],
                "sections": list(dict.fromkeys(c["section"] for c in own)),
                "chunks": len(own),
                "words": len(doc["text"].split()),
            }
        )
    return summary
