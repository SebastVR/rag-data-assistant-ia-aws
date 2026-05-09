"""Router para scraping, indexación y consultas RAG."""

from fastapi import APIRouter, HTTPException
from urllib.parse import urlparse
from openai import OpenAI

from app.config.settings import settings
from app.schemas.scraping_schemas import (
    AskRequest,
    AskResponse,
    CrawlRequest,
    IndexRequest,
)
from app.services.opensearch_indexing_service import OpenSearchIndexingService
from app.services.scraping_service import ScrapingService

router = APIRouter(prefix="/api/v1/scraping", tags=["scraping"])


def _extract_domain(url: str) -> str:
    """Extrae el dominio de una URL."""
    netloc = urlparse(url).netloc
    if netloc.startswith("www."):
        netloc = netloc[4:]
    return netloc


@router.post("/crawl")
def crawl_website(request: CrawlRequest):
    """
    Scrapea un sitio web y guarda los resultados en S3/MinIO.

    Args:
        request: Parámetros de scraping (url, max_pages, timeout)

    Returns:
        Resumen del scraping realizado
    """
    try:
        # Inicializar servicio de scraping
        scraping_service = ScrapingService(
            s3_endpoint_url=settings.s3_endpoint_url if settings.is_dev else None,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_region,
        )

        # Extraer dominio
        domain = _extract_domain(str(request.url))

        # Determinar bucket y prefix
        bucket = settings.raw_bucket if settings.is_dev else settings.raw_bucket
        prefix = f"{domain.replace('.', '_')}_scraped"

        # Ejecutar scraping
        result = scraping_service.crawl_and_save(
            start_url=str(request.url),
            bucket=bucket,
            prefix=prefix,
            max_pages=request.max_pages,
            timeout=request.timeout,
        )

        return {
            **result,
            "domain": domain,
            "message": f"Scraping completado: {result['pages_scraped']} páginas",
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en scraping: {str(e)}")


@router.post("/index")
def index_documents(request: IndexRequest):
    """
    Indexa documentos scrapeados en OpenSearch.

    Args:
        request: Parámetros de indexación (domain, bucket, prefix)

    Returns:
        Resumen de la indexación
    """
    try:
        # Inicializar servicio de indexación
        indexing_service = OpenSearchIndexingService()

        # Determinar bucket y prefix
        bucket = request.bucket or (
            settings.raw_bucket if settings.is_dev else settings.raw_bucket
        )
        prefix = request.prefix or f"{request.domain.replace('.', '_')}_scraped"

        # Asegurar que el índice existe
        indexing_service.ensure_index_exists()

        # Indexar documentos
        result = indexing_service.index_documents_from_s3(
            bucket=bucket, prefix=prefix, domain=request.domain
        )

        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])

        return {
            **result,
            "message": f"Indexación completada: {result['indexed']} documentos",
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en indexación: {str(e)}")


@router.post("/crawl-and-index")
def crawl_and_index(request: CrawlRequest):
    """
    Scrapea un sitio web e indexa los resultados en OpenSearch (pipeline completo).

    Args:
        request: Parámetros de scraping (url, max_pages, timeout)

    Returns:
        Resumen del scraping e indexación
    """
    try:
        # 1. Scraping
        scraping_service = ScrapingService(
            s3_endpoint_url=settings.s3_endpoint_url if settings.is_dev else None,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_region,
        )

        domain = _extract_domain(str(request.url))
        bucket = settings.raw_bucket if settings.is_dev else settings.raw_bucket
        prefix = f"{domain.replace('.', '_')}_scraped"

        scraping_result = scraping_service.crawl_and_save(
            start_url=str(request.url),
            bucket=bucket,
            prefix=prefix,
            max_pages=request.max_pages,
            timeout=request.timeout,
        )

        # 2. Indexación
        indexing_service = OpenSearchIndexingService()
        indexing_service.ensure_index_exists()

        indexing_result = indexing_service.index_documents_from_s3(
            bucket=bucket, prefix=prefix, domain=domain
        )

        return {
            "scraping": scraping_result,
            "indexing": indexing_result,
            "message": f"Pipeline completado: {scraping_result['pages_scraped']} páginas scrapeadas, {indexing_result['indexed']} documentos indexados",
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error en pipeline completo: {str(e)}"
        )


@router.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest):
    """
    Responde una pregunta usando documentos indexados en OpenSearch + LLM.

    Args:
        request: Pregunta y parámetros de búsqueda

    Returns:
        Respuesta generada con fuentes
    """
    try:
        # Inicializar servicio de indexación (también tiene búsqueda)
        indexing_service = OpenSearchIndexingService()

        # Buscar documentos relevantes
        hits = indexing_service.search_documents(
            query=request.question, top_k=request.top_k
        )

        if not hits:
            return AskResponse(
                answer="No encontré información relevante sobre tu pregunta en los documentos indexados.",
                session_id=request.session_id or "no-session",
                sources=[],
            )

        # Preparar contexto
        contexts = [hit["content"][:800] for hit in hits]  # Limitar cada contexto
        context_text = "\n\n".join(contexts)

        # Generar respuesta usando LLM
        # Generar respuesta con OpenAI si la clave está configurada
        if settings.openai_api_key:
            try:
                client = OpenAI(api_key=settings.openai_api_key)

                system_prompt = (
                    "Eres un asistente experto que responde preguntas basándose en documentos relevantes. "
                    "Usa la información del contexto proporcionado para generar respuestas precisas y útiles. "
                    "Si la información no es suficiente, indícalo claramente."
                )

                user_prompt = (
                    f"Contexto de documentos relevantes:\n\n{context_text}\n\n"
                    f"Pregunta del usuario: {request.question}\n\n"
                    f"Por favor, responde la pregunta basándote en el contexto proporcionado."
                )

                response = client.chat.completions.create(
                    model=settings.openai_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.7,
                    max_tokens=800,
                )

                answer = response.choices[0].message.content
            except Exception as e:
                # Fallback si OpenAI falla
                answer = (
                    f"[Error generando respuesta con LLM: {str(e)}]\n\n"
                    f"Encontré {len(hits)} documentos relevantes:\n\n{context_text[:500]}..."
                )
        else:
            # Modo desarrollo sin OpenAI
            answer = (
                f"[Modo desarrollo - OpenAI no configurado] Encontré {len(hits)} documentos relevantes.\n\n"
                f"Pregunta: {request.question}\n\n"
                f"Resumen de contexto encontrado:\n{context_text[:500]}..."
            )

        # Preparar fuentes
        sources = [
            {
                "title": hit["title"],
                "url": hit["url"],
                "snippet": hit["content_snippet"],
                "score": hit["score"],
            }
            for hit in hits
        ]

        return AskResponse(
            answer=answer,
            session_id=request.session_id or "generated-session",
            sources=sources,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error al responder pregunta: {str(e)}"
        )
