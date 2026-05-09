from typing import Any

from pydantic import BaseModel


class RagQueryRequest(BaseModel):
    question: str
    top_k: int = 5
    use_rerank: bool = True
    session_id: str | None = None


class RetrievalHit(BaseModel):
    score: float
    content: str
    metadata: dict[str, Any] = {}


class RagQueryResponse(BaseModel):
    answer: str
    session_id: str
    hits: list[RetrievalHit]
