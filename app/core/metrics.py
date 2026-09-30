"""Prometheus metrics — exposed at /metrics, scraped by monitoring systems."""

from prometheus_client import Counter, Histogram

QUERIES = Counter("askdocs_queries_total", "Total /query requests handled")
INGESTED_CHUNKS = Counter(
    "askdocs_ingested_chunks_total", "Total chunks embedded and stored"
)
TOKENS = Counter(
    "askdocs_llm_tokens_total", "LLM tokens used", ["type"]
)  # type = prompt | completion
QUERY_LATENCY = Histogram(
    "askdocs_query_latency_seconds", "End-to-end latency of a /query request"
)
LLM_FALLBACKS = Counter(
    "askdocs_llm_fallbacks_total",
    "Answers served by the extractive fallback because the LLM provider failed",
)
