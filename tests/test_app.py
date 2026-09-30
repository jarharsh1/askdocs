"""End-to-end API tests (offline: hash embeddings + keyless answers)."""

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # startup warms the index up in the background
        c.app.state.warmup.join(timeout=60)
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_ready_is_503_while_warming_up(client, monkeypatch):
    class StillWarming:
        def is_alive(self):
            return True

    monkeypatch.setattr(client.app.state, "warmup", StillWarming())
    r = client.get("/ready")
    assert r.status_code == 503 and r.json()["status"] == "warming_up"
    assert client.get("/health").status_code == 200  # liveness is unaffected


def test_ready_reports_index(client):
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json()["indexed_chunks"] > 0


def test_info_describes_providers_without_secrets(client):
    body = client.get("/info").json()
    assert body["llm"]["provider"] == "mock"
    assert body["embeddings"]["provider"] == "hash"
    assert body["vector_store"]["mode"] == "in-memory"
    assert body["index"]["chunks"] > 0 and body["index"]["documents"] > 0
    assert "api_key" not in json.dumps(body)


def test_documents_lists_the_corpus_with_sections(client):
    docs = client.get("/documents").json()["documents"]
    assert {"docker.md", "kubernetes.md", "rag.md"} <= {d["source"] for d in docs}
    k8s = next(d for d in docs if d["source"] == "kubernetes.md")
    assert k8s["title"] == "Kubernetes"
    assert "Health probes" in k8s["sections"]


def test_query_returns_cited_answer_sources_and_timings(client):
    body = client.post(
        "/query", json={"question": "What are Kubernetes liveness and readiness probes?"}
    ).json()
    top = body["sources"][0]
    assert (top["rank"], top["source"], top["section"]) == (1, "kubernetes.md", "Health probes")
    assert top["text"]
    assert "[1]" in body["answer"] and "livenessProbe" in body["answer"]
    assert body["timings"]["total_ms"] >= body["timings"]["retrieve_ms"] >= 0
    assert body["llm"]["provider"] == "mock"
    assert body["degraded"] is False and body["warning"] is None
    assert body["tokens"]["estimated"] is True


def test_question_outside_the_docs_is_refused(client):
    body = client.post("/query", json={"question": "Who won the football world cup?"}).json()
    assert body["answer"].startswith("I couldn't find that")


@pytest.mark.parametrize(
    "payload",
    [{"question": "   "}, {"question": "x" * 501}, {"question": "ok", "top_k": 0}, {}],
)
def test_invalid_queries_are_rejected(client, payload):
    assert client.post("/query", json=payload).status_code == 422


def test_reingest_is_idempotent(client):
    first = client.post("/ingest").json()
    second = client.post("/ingest").json()
    assert first == second and first["ingested_chunks"] > 0
    assert client.get("/ready").json()["indexed_chunks"] == first["ingested_chunks"]


def test_metrics_exposed(client):
    client.post("/query", json={"question": "What is RAG?"})
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "askdocs_queries_total" in r.text
