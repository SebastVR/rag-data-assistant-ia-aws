from fastapi import APIRouter
from functools import lru_cache

from app.schemas.rag_schemas import RagQueryRequest, RagQueryResponse
from app.services.rag_query_service import RagQueryService

router = APIRouter(prefix="/api/v1/rag", tags=["rag"])


@lru_cache(maxsize=1)
def get_service() -> RagQueryService:
    return RagQueryService()


@router.post("/query", response_model=RagQueryResponse)
def query(request: RagQueryRequest):
    return get_service().query(
        question=request.question,
        top_k=request.top_k,
        session_id=request.session_id,
    )
