"""End-to-end API tests using the offline hash embedder + mock LLM.

No network, no API keys, no external services — safe for CI.
"""

import os

os.environ["ASKDOCS_EMBEDDING_PROVIDER"] = "hash"
os.environ["ASKDOCS_LLM_PROVIDER"] = "mock"
os.environ["ASKDOCS_QDRANT_LOCATION"] = ":memory:"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def test_health():
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


def test_ready_reports_index():
    with TestClient(app) as client:  # startup auto-ingests
        r = client.get("/ready")
        assert r.status_code == 200
        assert r.json()["indexed_chunks"] > 0


def test_query_returns_grounded_answer_with_sources():
    with TestClient(app) as client:
        r = client.post("/query", json={"question": "What is RAG?"})
        assert r.status_code == 200
        body = r.json()
        assert body["answer"]
        assert len(body["sources"]) > 0
        assert body["sources"][0]["source"].endswith(".md")


def test_reingest_is_idempotent():
    with TestClient(app) as client:
        r = client.post("/ingest")
        assert r.status_code == 200
        assert r.json()["ingested_chunks"] > 0
