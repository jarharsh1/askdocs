"""Request/response models — define the API's data contract."""

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, examples=["What are Kubernetes probes?"])
    top_k: int | None = Field(default=None, ge=1, le=20)


class Source(BaseModel):
    source: str | None = None
    chunk_index: int | None = None
    score: float | None = None


class Tokens(BaseModel):
    prompt: int = 0
    completion: int = 0


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[Source]
    tokens: Tokens


class IngestResponse(BaseModel):
    ingested_chunks: int
    sources: int
