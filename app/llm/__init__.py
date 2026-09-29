"""LLM package + factory."""

from app.config import Settings
from app.llm.base import LLMClient


def get_llm(settings: Settings) -> LLMClient:
    provider = settings.llm_provider.lower()
    if provider == "mock":
        from app.llm.mock import MockLLM

        return MockLLM()
    if provider in {"openai", "groq", "nim", "nvidia"}:
        if not settings.llm_api_key:
            raise ValueError("ASKDOCS_LLM_API_KEY is required for the real LLM provider")
        from app.llm.openai_compatible import OpenAICompatibleLLM

        return OpenAICompatibleLLM(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
    raise ValueError(f"Unknown llm provider: {settings.llm_provider!r}")
