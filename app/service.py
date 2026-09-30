"""AskDocsService — wires all the pieces together (the orchestrator).

Two public actions mirror the two RAG flows:
- ingest(): corpus -> section chunks -> embed -> store            (Flow A)
- answer(): question -> retrieve -> generate (+ graceful fallback)  (Flow B)
"""

import os
import threading
import time
from pathlib import Path

from app import __version__
from app.config import Settings, resolve_path
from app.core import metrics
from app.core.logging import get_logger
from app.embeddings import get_embedder
from app.ingestion.loader import load_documents
from app.ingestion.pipeline import build_chunks, summarize_documents
from app.llm import build_llm, resolve_llm
from app.llm.base import Context, LLMResult
from app.llm.mock import MockLLM
from app.retrieval.retriever import Retriever
from app.vectorstore.qdrant_store import VectorStore

log = get_logger("askdocs.service")


def detect_runtime() -> str:
    if os.getenv("VERCEL"):
        return "vercel"
    if os.getenv("KUBERNETES_SERVICE_HOST"):
        return "kubernetes"
    if Path("/.dockerenv").exists():
        return "docker"
    return "local"


def _ms(seconds: float) -> float:
    return round(seconds * 1000, 1)


class AskDocsService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.embedder = get_embedder(settings)
        self.store = VectorStore(settings, dim=self.embedder.dim)
        self.retriever = Retriever(self.embedder, self.store, settings.top_k)
        self.llm_choice = resolve_llm(settings)
        self.llm = build_llm(self.llm_choice, settings)
        self._fallback = MockLLM()
        self._documents: list[dict] = []
        self._ingest_lock = threading.Lock()

    # ---- Flow A: ingestion ----
    def _load_corpus(self) -> tuple[list[dict], list[dict]]:
        docs = load_documents(resolve_path(self.settings.corpus_dir))
        chunks = build_chunks(docs, self.settings.chunk_size, self.settings.chunk_overlap)
        return docs, chunks

    @staticmethod
    def _embedding_texts(chunks: list[dict]) -> list[str]:
        # Embed the section heading with the body so headings help retrieval.
        return [f"{c['title']}\n{c['section']}\n{c['text']}" for c in chunks]

    def _prepare(self) -> tuple[list[dict], list[str]]:
        """Load + chunk the corpus and let the embedder learn corpus statistics."""
        docs, chunks = self._load_corpus()
        self._documents = summarize_documents(docs, chunks)
        texts = self._embedding_texts(chunks)
        self.embedder.fit(texts)
        return chunks, texts

    def _index(self, chunks: list[dict], texts: list[str]) -> None:
        start = time.perf_counter()
        vectors = self.embedder.embed(texts) if texts else []
        self.store.replace_all(vectors, chunks)
        metrics.INGESTED_CHUNKS.inc(len(chunks))
        log.info(
            "ingest: complete",
            extra={"extra_fields": {
                "chunks": len(chunks),
                "sources": len({c["source"] for c in chunks}),
                "ms": _ms(time.perf_counter() - start),
            }},
        )

    def ensure_index(self) -> None:
        """Load the corpus overview, and build the index if it's empty
        (a fresh process, a new serverless instance, an empty Qdrant)."""
        with self._ingest_lock:
            chunks, texts = self._prepare()
            if chunks and self.store.count() == 0:
                self._index(chunks, texts)

    def ingest(self) -> dict:
        """(Re)build the index from the corpus."""
        with self._ingest_lock:
            chunks, texts = self._prepare()
            self._index(chunks, texts)
        return {
            "ingested_chunks": len(chunks),
            "sources": len({c["source"] for c in chunks}),
        }

    def documents(self) -> list[dict]:
        return self._documents

    def info(self) -> dict:
        return {
            "service": "askdocs",
            "version": __version__,
            "runtime": detect_runtime(),
            "llm": self.llm_choice.public(),
            "embeddings": {
                "provider": self.embedder.provider,
                "model": self.embedder.model,
                "dim": self.embedder.dim,
            },
            "vector_store": {
                "backend": "qdrant",
                "mode": self.store.mode,
                "collection": self.store.collection,
            },
            "index": {"documents": len(self._documents), "chunks": self.store.count()},
            "top_k": self.settings.top_k,
        }

    # ---- Flow B: query ----
    def _generate(self, question: str, contexts: list[Context]) -> tuple[LLMResult, dict, str | None]:
        """Call the LLM; if a real provider fails, degrade to the extractive answer."""
        try:
            return self.llm.generate(question, contexts), self.llm_choice.public(), None
        except Exception as exc:
            if isinstance(self.llm, MockLLM):
                raise
            log.warning(
                "llm provider failed; serving extractive fallback",
                extra={"extra_fields": {"provider": self.llm_choice.provider, "error": type(exc).__name__}},
            )
            metrics.LLM_FALLBACKS.inc()
            warning = (
                f"{self.llm_choice.label} is unavailable right now ({type(exc).__name__}), "
                "so this answer was extracted directly from the documents."
            )
            fallback = {"provider": "mock", "model": None, "label": "Extractive (fallback)"}
            return self._fallback.generate(question, contexts), fallback, warning

    def answer(self, question: str, top_k: int | None = None) -> dict:
        start = time.perf_counter()
        hits = self.retriever.retrieve(question, top_k)
        retrieved = time.perf_counter()
        contexts = [
            Context(
                text=h.get("text", ""),
                source=h.get("source", ""),
                title=h.get("title", ""),
                section=h.get("section", ""),
            )
            for h in hits
        ]
        result, llm_info, warning = self._generate(question, contexts)
        done = time.perf_counter()

        metrics.QUERIES.inc()
        metrics.TOKENS.labels(type="prompt").inc(result.prompt_tokens)
        metrics.TOKENS.labels(type="completion").inc(result.completion_tokens)
        metrics.QUERY_LATENCY.observe(done - start)
        log.info(
            "query",
            extra={"extra_fields": {
                "question": question[:200],
                "hits": len(hits),
                "llm": llm_info["provider"],
                "degraded": warning is not None,
                "prompt_tokens": result.prompt_tokens,
                "completion_tokens": result.completion_tokens,
                "ms": _ms(done - start),
            }},
        )
        return {
            "question": question,
            "answer": result.answer,
            "sources": [
                {
                    "rank": rank,
                    "source": h.get("source"),
                    "title": h.get("title"),
                    "section": h.get("section"),
                    "chunk_index": h.get("chunk_index"),
                    "score": round(float(h.get("score", 0.0)), 4),
                    "text": h.get("text", ""),
                }
                for rank, h in enumerate(hits, 1)
            ],
            "tokens": {
                "prompt": result.prompt_tokens,
                "completion": result.completion_tokens,
                "estimated": result.estimated,
            },
            "timings": {
                "retrieve_ms": _ms(retrieved - start),
                "generate_ms": _ms(done - retrieved),
                "total_ms": _ms(done - start),
            },
            "llm": llm_info,
            "degraded": warning is not None,
            "warning": warning,
        }
