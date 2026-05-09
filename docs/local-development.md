# Ejecucion local (modo dev)

Este proyecto ahora soporta cambio de comportamiento con una sola variable:

- `APP_ENV=dev`: ejecuta y usa recursos locales cuando es posible.
- `APP_ENV=prod`: usa servicios AWS reales.

## Que se puede levantar localmente

1. API FastAPI (`ecs/api`) en Docker.
2. OpenSearch local para busqueda vectorial.
3. DynamoDB local para sesiones de chat.
4. MinIO como reemplazo S3 para pruebas de Lambdas.

## Inicio rapido

1. Copia variables locales:

```bash
cp .env.local.example .env.local
```

2. Asegura modo local:

```bash
# en .env.local
APP_ENV=dev
```

3. Levanta servicios locales:

```bash
docker compose -f docker-compose.local.yml --env-file .env.local up --build
```

4. Prueba salud del API:

```bash
curl http://localhost:8000/health
```

5. Consulta RAG:

```bash
curl -X POST http://localhost:8000/api/v1/rag/query \
  -H "Content-Type: application/json" \
  -d '{"question":"Hola","top_k":3}'
```

## Nota sobre Lambdas en local

- Las Lambdas se pueden probar por handler (pytest o invocacion directa).
- En `APP_ENV=dev`, `s3_trigger` no ejecuta Step Functions y responde en modo simulacion.
- `chunker`, `embedder` e `indexer` soportan `S3_ENDPOINT_URL` y OpenSearch local.

## Cambio a produccion

Cuando quieras volver al flujo AWS real:

1. Cambia `APP_ENV=prod`.
2. Completa variables AWS (OpenSearch endpoint, DynamoDB table, Bedrock/SageMaker).
3. Despliega con Terraform y ECS/Lambda.
