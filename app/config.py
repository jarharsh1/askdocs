"""Application configuration (12-factor: everything from environment variables).

Every setting can be overridden with an env var prefixed ``ASKDOCS_``
(e.g. ``ASKDOCS_TOP_K=6``). Provider keys also accept their usual names
(``GROQ_API_KEY``, ``NVIDIA_API_KEY``). The defaults need no API keys and no
external services.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_DEFAULT_MODEL = "openai/gpt-oss-120b"  # available on Groq's free tier
NIM_BASE_URL = "https://integrate.api.nvidia.com/v1"
NIM_DEFAULT_MODEL = "nvidia/llama-3.1-nemotron-70b-instruct"


def resolve_path(path: str) -> Path:
    """Resolve a relative path against the project root (not the CWD), so it
    works the same locally, in Docker, and in a serverless function."""
    p = Path(path)
    return p if p.is_absolute() else PROJECT_ROOT / p


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="ASKDOCS_", extra="ignore", populate_by_name=True
    )

    # --- data / ingestion ---
    corpus_dir: str = "data/corpus"
    chunk_size: int = 200      # max words per chunk; longer sections get split
    chunk_overlap: int = 40    # words carried over between split chunks

    # --- embeddings: "auto" (fastembed if installed, else hash) | "fastembed" | "hash" ---
    embedding_provider: str = "auto"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dim: int = 384          # fastembed model dimension
    hash_embedding_dim: int = 4096    # hash embedder dimension (fewer collisions)

    # --- vector store (Qdrant) ---
    # If qdrant_url is set, connect to a real server; else use in-process mode.
    qdrant_url: str | None = None
    qdrant_api_key: str | None = None
    qdrant_location: str = ":memory:"
    collection_name: str = "askdocs"

    # --- retrieval ---
    top_k: int = 4

    # --- LLM: "auto" | "mock" | "groq" | "nim" | "openai" (any OpenAI-compatible) ---
    # "auto" uses Groq if GROQ_API_KEY is set, else NIM if NVIDIA_API_KEY is set,
    # else the keyless extractive answerer.
    llm_provider: str = "auto"
    llm_base_url: str | None = None   # override the provider's endpoint
    llm_model: str | None = None      # override the provider's default model
    llm_api_key: str | None = None
    groq_api_key: str | None = Field(
        default=None, validation_alias=AliasChoices("ASKDOCS_GROQ_API_KEY", "GROQ_API_KEY")
    )
    nvidia_api_key: str | None = Field(
        default=None, validation_alias=AliasChoices("ASKDOCS_NVIDIA_API_KEY", "NVIDIA_API_KEY")
    )
    llm_temperature: float = 0.1
    llm_max_tokens: int = 1024         # headroom for reasoning models
    llm_reasoning_effort: str = "low"  # applied to reasoning models (gpt-oss)
    llm_timeout: float = 12.0          # seconds per request
    llm_max_retries: int = 1

    # --- app ---
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
