# Arquitectura objetivo (AWS)

## Flujo productivo

1. S3 guarda datos en 3 buckets: `raw`, `processed`, `embeddings`
2. Lambda `s3_trigger` recibe evento `ObjectCreated` del bucket `raw`
3. `s3_trigger` inicia Step Functions con `bucket`, `key`, `document_id`
4. Step Functions orquesta:
   - Chunker Lambda
   - Embedder Lambda (SageMaker/Bedrock)
   - Indexer Lambda (OpenSearch)
   - Persistencia en DynamoDB
   - Metricas en CloudWatch
5. API FastAPI en ECS Fargate consulta OpenSearch y genera respuesta con Bedrock/SageMaker
6. API persiste sesion de chat en DynamoDB
7. CloudWatch centraliza logs, metricas y alarmas
8. CloudTrail audita llamadas API

## Componentes

- **S3**: objetos crudos, chunks, embeddings
- **Lambda**: procesamiento desacoplado por etapa
- **Step Functions**: control de estados, retries, fallos
- **OpenSearch**: indice vectorial `knn_vector`
- **SageMaker/Bedrock**: embeddings y LLM
- **ECS Fargate**: API RAG de consulta
- **DynamoDB**: `pipeline_metadata` y `chat_sessions`
- **CloudWatch**: logs + metricas + alarmas
- **CloudTrail**: auditoria y compliance
