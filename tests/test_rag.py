"""Unit tests for the RAG building blocks (no network, no API keys)."""

from types import SimpleNamespace as NS

import pytest

from app.config import Settings
from app.core.text import split_units, tokenize, unwrap
from app.embeddings.hash_embedder import HashEmbedder
from app.ingestion.chunker import chunk_document, split_sections
from app.llm import LLMChoice, resolve_llm
from app.llm.base import Context, LLMClient
from app.llm.mock import NOT_FOUND, MockLLM
from app.service import AskDocsService

DOC = """# Guide

Intro text that is
hard-wrapped across lines.

## Setup
Install it:
- step one
  continues here
- step two

```bash
# not a heading
echo hi
```

## Usage
Run the thing.
"""

CTX = [
    Context(
        text="A **container** is a running instance of an image. Images are blueprints.",
        source="docker.md",
        title="Docker",
        section="Images vs containers",
    ),
    Context(
        text="Kubernetes restarts failed containers.",
        source="kubernetes.md",
        title="Kubernetes",
        section="Core objects",
    ),
]


def make_settings(**overrides) -> Settings:
    values = dict(
        embedding_provider="hash",
        llm_provider="mock",
        qdrant_location=":memory:",
        qdrant_url=None,
        llm_api_key=None,
        groq_api_key=None,
        nvidia_api_key=None,
    )
    values.update(overrides)
    return Settings(_env_file=None, **values)


# ---- text utilities ----
def test_unwrap_joins_wrapped_lines_but_keeps_list_items():
    text = unwrap(DOC)
    assert "Intro text that is hard-wrapped across lines." in text
    assert "- step one continues here" in text
    assert "\n- step two" in text


def test_split_units_returns_whole_sentences():
    units = split_units("First sentence here. Second one\ncontinues.\n- a bullet")
    assert units == ["First sentence here.", "Second one continues.", "a bullet"]


def test_tokenize_stems_drops_stopwords_and_splits_camel_case():
    assert tokenize("What are the probes?") == ["prob"]
    assert {"liveness", "prob"} <= set(tokenize("livenessProbe"))
    assert tokenize("embed") == tokenize("embedding") == tokenize("embeddings")


# ---- chunking ----
def test_split_sections_uses_headings_and_ignores_code():
    sections = split_sections(unwrap(DOC), "Guide")
    assert [title for title, _ in sections] == ["Guide", "Setup", "Usage"]
    assert "# not a heading" in sections[1][1]


def test_chunk_document_carries_title_and_section():
    chunks = chunk_document({"source": "guide.md", "title": "Guide", "text": DOC})
    assert [c["section"] for c in chunks] == ["Guide", "Setup", "Usage"]
    assert all(c["source"] == "guide.md" and c["title"] == "Guide" for c in chunks)
    assert [c["chunk_index"] for c in chunks] == [0, 1, 2]


def test_long_sections_split_on_lines_with_overlap():
    body = "\n".join(f"- Line {i} " + "word " * 9 for i in range(30))  # 12 words per line
    chunks = chunk_document({"source": "x.md", "title": "X", "text": f"## Big\n{body}"},
                            chunk_size=50, overlap=12)
    assert len(chunks) > 1
    assert all(len(c["text"].split()) <= 50 for c in chunks)
    assert chunks[0]["text"].splitlines()[-1] == chunks[1]["text"].splitlines()[0]


def test_huge_paragraph_falls_back_to_word_windows():
    chunks = chunk_document({"source": "w.md", "title": "W", "text": "## Wall\n" + "word " * 500},
                            chunk_size=100, overlap=20)
    assert len(chunks) >= 5
    assert all(len(c["text"].split()) <= 100 for c in chunks)


# ---- embeddings ----
def test_hash_embedder_is_deterministic_normalised_and_lexical():
    emb = HashEmbedder(256)
    a = emb.embed_one("Kubernetes health probes")
    assert a == emb.embed_one("Kubernetes health probes")
    assert abs(sum(v * v for v in a) - 1) < 1e-9

    def dot(x, y):
        return sum(i * j for i, j in zip(x, y))

    assert dot(a, emb.embed_one("health probe checks in kubernetes")) > dot(
        a, emb.embed_one("docker image layers")
    )


def test_hash_embedder_handles_text_without_keywords():
    vec = HashEmbedder(64).embed_one("what is the")
    assert abs(sum(v * v for v in vec) - 1) < 1e-9


# ---- keyless answerer ----
def test_mock_llm_extracts_cited_sentences():
    result = MockLLM().generate("What is a container?", CTX)
    assert result.answer == "A **container** is a running instance of an image. [1]"
    assert result.estimated


def test_mock_llm_refuses_when_nothing_matches():
    assert MockLLM().generate("Who won the world cup?", CTX).answer == NOT_FOUND


# ---- provider selection ----
def test_auto_llm_is_keyless_without_keys():
    assert resolve_llm(make_settings(llm_provider="auto")).provider == "mock"


def test_auto_llm_uses_groq_then_nim_keys():
    groq = resolve_llm(make_settings(llm_provider="auto", groq_api_key="gk"))
    assert (groq.provider, groq.model) == ("groq", "openai/gpt-oss-120b")
    nim = resolve_llm(make_settings(llm_provider="auto", nvidia_api_key="nk"))
    assert nim.provider == "nim" and nim.base_url == "https://integrate.api.nvidia.com/v1"


def test_llm_choice_never_exposes_the_key():
    choice = resolve_llm(make_settings(llm_provider="groq", groq_api_key="secret-key"))
    assert "secret-key" not in repr(choice)
    assert "secret-key" not in str(choice.public())


def test_explicit_provider_without_key_fails_fast():
    with pytest.raises(ValueError):
        resolve_llm(make_settings(llm_provider="groq"))


def test_generic_endpoint_is_labelled_by_vendor():
    choice = resolve_llm(make_settings(
        llm_provider="openai", llm_api_key="k",
        llm_base_url="https://integrate.api.nvidia.com/v1", llm_model="x/y",
    ))
    assert (choice.provider, choice.model) == ("nim", "x/y")


# ---- real-LLM client (network faked) ----
def test_openai_compatible_request_shape_and_empty_answer(monkeypatch):
    from app.llm.openai_compatible import OpenAICompatibleLLM

    llm = OpenAICompatibleLLM("https://example.test/v1", "k", "openai/gpt-oss-120b",
                              reasoning_effort="low")
    sent = {}

    def fake_create(**kwargs):
        sent.update(kwargs)
        return NS(choices=[NS(message=NS(content="Grounded answer [1]"))],
                  usage=NS(prompt_tokens=120, completion_tokens=30))

    monkeypatch.setattr(llm.client.chat.completions, "create", fake_create)
    result = llm.generate("What is a container?", CTX)
    assert (result.answer, result.prompt_tokens, result.completion_tokens) == ("Grounded answer [1]", 120, 30)
    assert sent["reasoning_effort"] == "low"
    assert sent["messages"][0]["role"] == "system"
    assert "[1] Docker › Images vs containers" in sent["messages"][1]["content"]

    monkeypatch.setattr(llm.client.chat.completions, "create",
                        lambda **kw: NS(choices=[NS(message=NS(content=""))], usage=None))
    with pytest.raises(ValueError):
        llm.generate("What is a container?", CTX)


def test_reasoning_effort_only_for_reasoning_models():
    from app.llm.openai_compatible import OpenAICompatibleLLM

    other = OpenAICompatibleLLM("https://example.test/v1", "k",
                                "nvidia/llama-3.1-nemotron-70b-instruct", reasoning_effort="low")
    assert other.reasoning_effort is None


# ---- graceful degradation ----
class _ProviderDown(LLMClient):
    def generate(self, question, contexts):
        raise TimeoutError("provider down")


def test_llm_failure_degrades_to_extractive_answer():
    service = AskDocsService(make_settings())
    service.ensure_index()
    service.llm = _ProviderDown()
    service.llm_choice = LLMChoice("groq", "openai/gpt-oss-120b", "https://api.groq.com/openai/v1", "k")

    res = service.answer("What are Kubernetes health probes?")
    assert res["degraded"] is True and "TimeoutError" in res["warning"]
    assert res["llm"]["provider"] == "mock"
    assert "[1]" in res["answer"]
