"""Keyless 'LLM': builds a grounded, cited answer directly from the retrieved
context (extractive). Lets the whole pipeline run with no API key or network.
"""

from app.llm.base import LLMClient, LLMResult


class MockLLM(LLMClient):
    def generate(self, question: str, contexts: list[str]) -> LLMResult:
        if not contexts:
            return LLMResult(
                answer="I don't know — no relevant context was found in the documents."
            )
        snippet = contexts[0].strip()
        if len(snippet) > 600:
            snippet = snippet[:600].rsplit(" ", 1)[0] + "…"
        answer = (
            f"{snippet} [1]\n\n"
            "— (Grounded answer assembled from retrieved context. Set "
            "ASKDOCS_LLM_PROVIDER=openai with a Groq/NVIDIA-NIM key for fluent, "
            "generative answers.)"
        )
        prompt_tokens = sum(len(c.split()) for c in contexts) + len(question.split())
        return LLMResult(
            answer=answer,
            prompt_tokens=prompt_tokens,
            completion_tokens=len(answer.split()),
        )
