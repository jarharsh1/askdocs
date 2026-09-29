"""AskDocsService — wires all the pieces together (the orchestrator).

Two public actions mirror the two RAG flows:
- ingest(): corpus -> chunk -> embed -> store        (Flow A)
- answer(): question -> retrieve -> generate         (Flow B)
"""

import time

from app.config import Settings
from app.core import metrics
from app.core.logging import get_logger
from app.embeddings import get_embedder
from app.ingestion.pipeline import build_chunks
from app.llm import get_llm
from app.retrieval.retriever import Retriever
from app.vectorstore.qdrant_store import VectorStore

log = get_logger("askdocs.service")


class AskDocsService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.embedder = get_embedder(settings)
        self.store = VectorStore(settings, dim=self.embedder.dim)
        self.retriever = Retriever(self.embedder, self.store, settings.top_k)
        self.llm = get_llm(settings)

    # ---- Flow A: ingestion ----
    def ingest(self, clear: bool = True) -> dict:
        if clear:
            self.store.clear()
        chunks = build_chunks(
            self.settings.corpus_dir,
            self.settings.chunk_size,
            self.settings.chunk_overlap,
        )
        if not chunks:
            log.info("ingest: no documents found", extra={"extra_fields": {"corpus_dir": self.settings.corpus_dir}})
            return {"ingested_chunks": 0, "sources": 0}
        vectors = self.embedder.embed([c["text"] for c in chunks])
        self.store.upsert(vectors, chunks)
        metrics.INGESTED_CHUNKS.inc(len(chunks))
        sources = len({c["source"] for c in chunks})
        log.info("ingest: complete", extra={"extra_fields": {"chunks": len(chunks), "sources": sources}})
        return {"ingested_chunks": len(chunks), "sources": sources}

    # ---- Flow B: query ----
    def answer(self, question: str, top_k: int | None = None) -> dict:
        start = time.perf_counter()
        hits = self.retriever.retrieve(question, top_k)
        contexts = [h["text"] for h in hits]
        result = self.llm.generate(question, contexts)

        metrics.QUERIES.inc()
        metrics.TOKENS.labels(type="prompt").inc(result.prompt_tokens)
        metrics.TOKENS.labels(type="completion").inc(result.completion_tokens)
        metrics.QUERY_LATENCY.observe(time.perf_counter() - start)

        log.info(
            "query",
            extra={"extra_fields": {
                "question": question,
                "hits": len(hits),
                "prompt_tokens": result.prompt_tokens,
                "completion_tokens": result.completion_tokens,
            }},
        )
        return {
            "question": question,
            "answer": result.answer,
            "sources": [
                {
                    "source": h.get("source"),
                    "chunk_index": h.get("chunk_index"),
                    "score": round(float(h.get("score", 0.0)), 4),
                }
                for h in hits
            ],
            "tokens": {
                "prompt": result.prompt_tokens,
                "completion": result.completion_tokens,
            },
        }
