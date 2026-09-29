"""Real generation via any OpenAI-compatible endpoint (Groq, NVIDIA NIM, ...).

Only the base URL, model, and key change between providers:
- Groq: base_url=https://api.groq.com/openai/v1
- NVIDIA NIM: base_url=https://integrate.api.nvidia.com/v1
"""

from app.llm.base import LLMClient, LLMResult
from app.llm.prompt import build_prompt


class OpenAICompatibleLLM(LLMClient):
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        temperature: float = 0.1,
        max_tokens: int = 512,
    ):
        from openai import OpenAI  # lazy import — only when this provider is used

        self.client = OpenAI(base_url=base_url, api_key=api_key)
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def generate(self, question: str, contexts: list[str]) -> LLMResult:
        system, user = build_prompt(question, contexts)
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        usage = resp.usage
        return LLMResult(
            answer=resp.choices[0].message.content or "",
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
        )
