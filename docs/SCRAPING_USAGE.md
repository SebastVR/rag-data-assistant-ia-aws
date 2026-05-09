# Guía de uso: Scraping + OpenSearch + RAG

Este documento explica cómo usar los nuevos endpoints de scraping, indexación y consultas RAG.

## Endpoints disponibles

### 1. Scraping completo + indexación automática

**POST** `/api/v1/scraping/crawl-and-index`

Este endpoint realiza el proceso completo: scrapea un sitio web y luego indexa los resultados en OpenSearch.

**Request:**
```json
{
  "url": "https://www.bbva.com.co/",
  "max_pages": 5,
  "timeout": 20
}
```

**Response:**
```json
{
  "scraping": {
    "status": "completed",
    "pages_scraped": 5,
    "bucket": "rag-raw-local",
    "prefix": "bbva_com_co_scraped",
    "manifest_key": "bbva_com_co_scraped/manifest.json"
  },
  "indexing": {
    "indexed": 5,
    "errors": null,
    "index": "rag-documents",
    "bucket": "rag-raw-local",
    "prefix": "bbva_com_co_scraped"
  },
  "message": "Pipeline completado: 5 páginas scrapeadas, 5 documentos indexados"
}
```

**Ejemplo con curl:**
```bash
curl -X POST http://localhost:8000/api/v1/scraping/crawl-and-index \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.bbva.com.co/",
    "max_pages": 5,
    "timeout": 20
  }'
```

---

### 2. Solo scraping (sin indexación)

**POST** `/api/v1/scraping/crawl`

**Request:**
```json
{
  "url": "https://www.bbva.com.co/",
  "max_pages": 10,
  "timeout": 20
}
```

---

### 3. Solo indexación (documentos ya scrapeados)

**POST** `/api/v1/scraping/index`

**Request:**
```json
{
  "domain": "bbva.com.co",
  "bucket": "rag-raw-local",
  "prefix": "bbva_com_co_scraped"
}
```

---

### 4. Hacer preguntas sobre documentos indexados

**POST** `/api/v1/scraping/ask`

Este endpoint busca en OpenSearch documentos relevantes y genera una respuesta usando LLM (en desarrollo, retorna contexto encontrado).

**Request:**
```json
{
  "question": "¿Qué servicios ofrece BBVA?",
  "top_k": 3
}
```

**Response:**
```json
{
  "answer": "[Modo desarrollo] Encontré 3 documentos relevantes.\n\nPregunta: ¿Qué servicios ofrece BBVA?\n\nResumen de contexto encontrado:\n...",
  "session_id": "generated-session",
  "sources": [
    {
      "title": "Servicios BBVA",
      "url": "s3://rag-raw-local/bbva_com_co_scraped/doc_123.json",
      "snippet": "BBVA ofrece productos y servicios financieros...",
      "score": 0.95
    }
  ]
}
```

**Ejemplo con curl:**
```bash
curl -X POST http://localhost:8000/api/v1/scraping/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "¿Qué servicios ofrece BBVA?",
    "top_k": 3
  }'
```

---

## Flujo de trabajo completo

### Paso 1: Scrapear e indexar
```bash
curl -X POST http://localhost:8000/api/v1/scraping/crawl-and-index \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.bbva.com.co/",
    "max_pages": 5,
    "timeout": 20
  }'
```

### Paso 2: Hacer preguntas
```bash
curl -X POST http://localhost:8000/api/v1/scraping/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "¿Qué servicios bancarios ofrece BBVA en Colombia?",
    "top_k": 3
  }'
```

---

## Verificar que todo funciona

### 1. Verificar que el stack está corriendo:
```bash
cd /home/integral/DevUser/rag-data-assistant-ia-aws
docker compose -f docker-compose.local.yml --env-file .env.local ps
```

### 2. Verificar OpenSearch:
```bash
curl -u admin:Admin123!Test@456 http://localhost:9200/_cat/indices
```

### 3. Verificar MinIO:
Accede a http://localhost:9001 con:
- Usuario: minioadmin
- Password: minioadmin123

### 4. Ver logs de la API:
```bash
docker compose -f docker-compose.local.yml --env-file .env.local logs -f api
```

---

## Documentación de OpenAPI

La documentación interactiva está disponible en:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Notas de desarrollo

- **Embeddings en desarrollo**: En modo `dev`, se generan embeddings simples usando hash SHA256. Para producción, configurar Bedrock o SageMaker.
- **LLM en desarrollo**: En modo `dev`, el endpoint `/ask` retorna el contexto encontrado sin generar respuesta completa. Para usar OpenAI, agregar integración en `scraping_router.py`.
- **Límites**: Por defecto, el scraping está limitado a 10 páginas máximo por request para evitar sobrecargas.

---

## Troubleshooting

### Error: "No encontré información relevante"
- Verifica que hayas indexado documentos primero usando `/crawl-and-index` o `/index`.
- Verifica que OpenSearch esté corriendo: `curl http://localhost:9200`

### Error: "Error listing S3 objects"
- Verifica que MinIO esté corriendo y accesible.
- Verifica que los buckets existan en MinIO Console.

### Error de conexión a OpenSearch
- Verifica que OpenSearch esté saludable: `docker compose ps`
- Verifica la URL en `.env.local`: `LOCAL_OPENSEARCH_URL=http://opensearch:9200`
