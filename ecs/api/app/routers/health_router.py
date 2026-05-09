from fastapi import APIRouter

from app.config.settings import settings

router = APIRouter(tags=["health"])


@router.get("/")
def root():
    return {"message": "RAG API running", "app_name": settings.app_name}


@router.get("/health")
def health():
    return {"status": "ok"}
