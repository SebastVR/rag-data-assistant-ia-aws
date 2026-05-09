# Mapeo de `rag-data-assistant-ia` a AWS

## Ingestion y pipeline

- Original: Celery + workers + Qdrant + MinIO
- AWS: Lambda + Step Functions + OpenSearch + S3

## Consulta RAG

- Original: FastAPI -> embeddings locales -> Qdrant -> LLM local/Bedrock
- AWS: FastAPI (ECS) -> Bedrock/SageMaker embeddings -> OpenSearch -> Bedrock/SageMaker LLM

## Persistencia

- Original: PostgreSQL para sesiones y metadata
- AWS: DynamoDB para sesiones y metadata operativa

## Observabilidad

- Original: Flower + logs de contenedores
- AWS: CloudWatch (dashboards, alarms, logs)

## Auditoria

- Original: limitada a logs internos
- AWS: CloudTrail para auditoria de API calls
