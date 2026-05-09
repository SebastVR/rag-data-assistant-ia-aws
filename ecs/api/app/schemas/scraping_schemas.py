"""Schemas para scraping e indexación."""
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class CrawlRequest(BaseModel):
    """Request para iniciar scraping."""

    url: HttpUrl = Field(..., description="URL base para iniciar el crawling")
    max_pages: Optional[int] = Field(
        default=10, ge=1, le=100, description="Número máximo de páginas a scrapear"
    )
    timeout: Optional[int] = Field(
        default=20, ge=5, le=60, description="Timeout en segundos para cada request"
    )


class IndexRequest(BaseModel):
    """Request para indexar documentos en OpenSearch."""

    domain: str = Field(..., description="Dominio de los documentos a indexar")
    bucket: Optional[str] = Field(
        default=None, description="Bucket S3/MinIO donde están los documentos"
    )
    prefix: Optional[str] = Field(
        default=None, description="Prefijo/carpeta en S3 para filtrar documentos"
    )


class AskRequest(BaseModel):
    """Request para hacer una pregunta sobre documentos indexados."""

    question: str = Field(..., min_length=3, description="Pregunta a responder")
    domain: Optional[str] = Field(
        default=None, description="Filtrar por dominio específico"
    )
    top_k: Optional[int] = Field(
        default=3, ge=1, le=10, description="Número de documentos a recuperar"
    )
    session_id: Optional[str] = Field(
        default=None, description="ID de sesión para tracking"
    )


class AskResponse(BaseModel):
    """Response para una pregunta."""

    answer: str = Field(..., description="Respuesta generada")
    session_id: str = Field(..., description="ID de la sesión")
    sources: list = Field(default_factory=list, description="Fuentes utilizadas")
