"""LLM package: provider resolution + factory."""

from dataclasses import dataclass, field

from app.config import (
    GROQ_BASE_URL,
    GROQ_DEFAULT_MODEL,
    NIM_BASE_URL,
    NIM_DEFAULT_MODEL,
    Settings,
)
from app.llm.base import LLMClient

_NAMES = {
    "mock": "Extractive (keyless)",
    "groq": "Groq",
    "nim": "NVIDIA NIM",
    "openai": "OpenAI-compatible",
}


@dataclass(frozen=True)
class LLMChoice:
    """Which LLM backs the answers — resolved once from settings."""

    provider: str  # mock | groq | nim | openai
    model: str | None = None
    base_url: str | None = None
    api_key: str | None = field(default=None, repr=False)

    @property
    def label(self) -> str:
        name = _NAMES.get(self.provider, self.provider)
        return f"{name} · {self.model}" if self.model else name

    def public(self) -> dict:
        """Safe to send to clients — never includes the key."""
        return {"provider": self.provider, "model": self.model, "label": self.label}


def resolve_llm(settings: Settings) -> LLMChoice:
    provider = settings.llm_provider.lower()
    if provider == "nvidia":
        provider = "nim"
    if provider == "auto":
        if settings.groq_api_key:
            provider = "groq"
        elif settings.nvidia_api_key:
            provider = "nim"
        elif settings.llm_api_key:
            provider = "openai"
        else:
            return LLMChoice("mock")

    if provider == "mock":
        return LLMChoice("mock")
    if provider == "groq":
        key = settings.llm_api_key or settings.groq_api_key
        base, model = GROQ_BASE_URL, GROQ_DEFAULT_MODEL
    elif provider == "nim":
        key = settings.llm_api_key or settings.nvidia_api_key
        base, model = NIM_BASE_URL, NIM_DEFAULT_MODEL
    elif provider == "openai":
        key = settings.llm_api_key or settings.groq_api_key or settings.nvidia_api_key
        base, model = GROQ_BASE_URL, GROQ_DEFAULT_MODEL
    else:
        raise ValueError(f"Unknown llm provider: {settings.llm_provider!r}")
    if not key:
        raise ValueError(f"An API key is required for the {provider!r} LLM provider")

    base = settings.llm_base_url or base
    model = settings.llm_model or model
    if provider == "openai":  # name the real vendor behind a generic endpoint
        if "groq.com" in base:
            provider = "groq"
        elif "nvidia.com" in base:
            provider = "nim"
    return LLMChoice(provider, model, base, key)


def build_llm(choice: LLMChoice, settings: Settings) -> LLMClient:
    if choice.provider == "mock":
        from app.llm.mock import MockLLM

        return MockLLM()
    from app.llm.openai_compatible import OpenAICompatibleLLM

    return OpenAICompatibleLLM(
        base_url=choice.base_url,
        api_key=choice.api_key,
        model=choice.model,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
        reasoning_effort=settings.llm_reasoning_effort,
        timeout=settings.llm_timeout,
        max_retries=settings.llm_max_retries,
    )


def get_llm(settings: Settings) -> LLMClient:
    return build_llm(resolve_llm(settings), settings)
