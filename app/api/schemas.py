"""Request/response models — the API's data contract."""

from pydantic import BaseModel, Field, field_validator


class QueryRequest(BaseModel):
    question: str = Field(
        ..., min_length=1, max_length=500, examples=["What are Kubernetes health probes?"]
    )
    top_k: int | None = Field(default=None, ge=1, le=10)

    @field_validator("question")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question must not be blank")
        return value


class Source(BaseModel):
    rank: int
    source: str | None = None
    title: str | None = None
    section: str | None = None
    chunk_index: int | None = None
    score: float
    text: str = ""


class Tokens(BaseModel):
    prompt: int = 0
    completion: int = 0
    estimated: bool = False


class Timings(BaseModel):
    retrieve_ms: float
    generate_ms: float
    total_ms: float


class LLMInfo(BaseModel):
    provider: str
    model: str | None = None
    label: str


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[Source]
    tokens: Tokens
    timings: Timings
    llm: LLMInfo
    degraded: bool = False
    warning: str | None = None


class IngestResponse(BaseModel):
    ingested_chunks: int
    sources: int


class EmbeddingInfo(BaseModel):
    provider: str
    model: str
    dim: int


class VectorStoreInfo(BaseModel):
    backend: str
    mode: str
    collection: str


class IndexInfo(BaseModel):
    documents: int
    chunks: int


class InfoResponse(BaseModel):
    service: str
    version: str
    runtime: str
    llm: LLMInfo
    embeddings: EmbeddingInfo
    vector_store: VectorStoreInfo
    index: IndexInfo
    top_k: int


class DocumentInfo(BaseModel):
    source: str
    title: str
    sections: list[str]
    chunks: int
    words: int


class DocumentsResponse(BaseModel):
    documents: list[DocumentInfo]
