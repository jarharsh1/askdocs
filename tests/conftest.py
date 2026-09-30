"""Test setup: run fully offline — hash embeddings, keyless LLM, in-memory Qdrant."""

import os

os.environ.update(
    ASKDOCS_EMBEDDING_PROVIDER="hash",
    ASKDOCS_LLM_PROVIDER="mock",
    ASKDOCS_QDRANT_LOCATION=":memory:",
)
for _key in ("GROQ_API_KEY", "NVIDIA_API_KEY", "ASKDOCS_LLM_API_KEY", "ASKDOCS_QDRANT_URL"):
    os.environ.pop(_key, None)
