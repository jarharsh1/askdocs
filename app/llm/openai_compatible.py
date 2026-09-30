"""Real generation via any OpenAI-compatible endpoint (Groq, NVIDIA NIM, ...).

Only the base URL, model and key change between providers:
- Groq:       https://api.groq.com/openai/v1
- NVIDIA NIM: https://integrate.api.nvidia.com/v1
"""

from app.llm.base import Context, LLMClient, LLMResult
from app.llm.prompt import build_prompt


class OpenAICompatibleLLM(LLMClient):
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        temperature: float = 0.1,
        max_tokens: int = 1024,
        reasoning_effort: str | None = None,
        timeout: float = 12.0,
        max_retries: int = 1,
    ):
        from openai import OpenAI  # lazy import — only when this provider is used

        self.client = OpenAI(
            base_url=base_url, api_key=api_key, timeout=timeout, max_retries=max_retries
        )
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        # Reasoning models (gpt-oss) think before answering; keep that short.
        self.reasoning_effort = reasoning_effort if "gpt-oss" in model else None

    def generate(self, question: str, contexts: list[Context]) -> LLMResult:
        system, user = build_prompt(question, contexts)
        extra = {"reasoning_effort": self.reasoning_effort} if self.reasoning_effort else {}
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            **extra,
        )
        answer = (resp.choices[0].message.content or "").strip()
        if not answer:  # e.g. the token budget went entirely to reasoning
            raise ValueError("the model returned an empty answer")
        usage = resp.usage
        return LLMResult(
            answer=answer,
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
        )
