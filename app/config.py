"""Application configuration (12-factor: everything from environment variables).

All settings can be overridden with env vars prefixed ``ASKDOCS_``, e.g.
``ASKDOCS_LLM_PROVIDER=openai``. Defaults are chosen so the app runs with
**zero external services and zero API keys** (in-memory vector store, local
hash embeddings option, mock LLM).
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="ASKDOCS_", extra="ignore"
    )

    # --- data / ingestion ---
    corpus_dir: str = "data/corpus"
    chunk_size: int = 200      # words per chunk
    chunk_overlap: int = 40    # overlapping words between chunks

    # --- embeddings: "fastembed" (real, local, no key) or "hash" (offline/tests) ---
    embedding_provider: str = "fastembed"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dim: int = 384

    # --- vector store (Qdrant) ---
    # If qdrant_url is set, connect to a real server; else use in-process mode.
    qdrant_url: str | None = None
    qdrant_api_key: str | None = None
    qdrant_location: str = ":memory:"   # in-process store (no server needed)
    collection_name: str = "askdocs"

    # --- retrieval ---
    top_k: int = 4

    # --- LLM: "mock" (keyless) or "openai" (Groq / NVIDIA NIM, OpenAI-compatible) ---
    llm_provider: str = "mock"
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"
    llm_api_key: str | None = None
    llm_temperature: float = 0.1
    llm_max_tokens: int = 512

    # --- app ---
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
