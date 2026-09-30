"""Retrieval evaluation — a regression gate for chunking/embedding changes.

data/eval/retrieval.jsonl holds paraphrased questions with the document and
section that answers them. If a change to chunking, embeddings or the corpus
makes retrieval worse, this test fails in CI.
"""

import json
import re
from pathlib import Path

from app.config import Settings
from app.service import AskDocsService

CASES = [
    json.loads(line)
    for line in (Path(__file__).resolve().parent.parent / "data/eval/retrieval.jsonl")
    .read_text()
    .splitlines()
    if line.strip()
]


def _service() -> AskDocsService:
    settings = Settings(_env_file=None, embedding_provider="hash", llm_provider="mock",
                        groq_api_key=None, nvidia_api_key=None, llm_api_key=None)
    service = AskDocsService(settings)
    service.ensure_index()
    return service


def test_retrieval_quality_on_the_eval_set():
    service = _service()
    settings = service.settings

    doc_at_1 = section_in_top_k = 0
    misses = []
    for case in CASES:
        hits = service.retriever.retrieve(case["question"])  # top_k from settings
        found = [(h["source"], h["section"]) for h in hits]
        want = (case["source"], case["section"])
        doc_at_1 += found[0][0] == case["source"]
        section_in_top_k += want in found
        if want not in found:
            misses.append(f"{case['question']!r}: wanted {want}, got {found[0]}")

    n = len(CASES)
    report = f"doc@1={doc_at_1}/{n} section@{settings.top_k}={section_in_top_k}/{n}; misses: {misses}"
    assert doc_at_1 / n >= 0.85, report
    assert section_in_top_k / n >= 0.85, report


def test_keyless_answers_cite_the_right_section():
    """Citation accuracy: the [n] markers in the answer point at the section
    that really answers the question."""
    service = _service()
    correct, misses = 0, []
    for case in CASES:
        res = service.answer(case["question"])
        cited = {int(n) for n in re.findall(r"\[(\d+)\]", res["answer"])}
        cited_sections = {(s["source"], s["section"]) for s in res["sources"] if s["rank"] in cited}
        if (case["source"], case["section"]) in cited_sections:
            correct += 1
        else:
            misses.append(case["question"])
    assert correct / len(CASES) >= 0.75, f"{correct}/{len(CASES)} correct; misses: {misses}"
