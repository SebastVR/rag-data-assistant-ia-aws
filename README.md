# rag-data-assistant-ia-aws

Replica productiva de `rag-data-assistant-ia` sobre AWS.

## Objetivo

Implementar el flujo completo:

1. S3 guarda: 3 buckets (`raw`, `processed`, `embeddings`)
2. Lambda detecta: `s3_trigger` inicia Step Functions
3. Step Functions: Chunk -> Embed -> Index -> DynamoDB -> CloudWatch
4. SageMaker/Bedrock: embeddings y respuesta LLM
5. OpenSearch: indexacion vectorial k-NN
6. FastAPI (ECS Fargate): consulta RAG
7. DynamoDB: sesion y metadata
8. CloudWatch: logs, metricas y alarmas
9. CloudTrail: auditoria

## Estructura

- `infrastructure/`: Terraform (IaC)
- `lambda/`: Lambdas de pipeline
- `stepfunctions/`: definicion del workflow
- `ecs/api/`: API FastAPI para consulta
- `docs/`: arquitectura y mapeo
- `scripts/`: utilidades de despliegue

## Comandos base

```bash
cd infrastructure
terraform init
terraform plan -var-file=terraform.tfvars
terraform apply -var-file=terraform.tfvars
```

```bash
# Probar pipeline (cuando este desplegado)
aws s3 cp test.json s3://<raw-bucket>/scraped/test.json
```

## Documentacion clave

- `docs/architecture.md`
- `docs/mapping-from-original.md`
- `docs/deployment.md`
- `docs/local-development.md`
- `stepfunctions/rag_pipeline.asl.json`

## Modo local con una variable

El proyecto soporta cambio de modo con `APP_ENV`:

- `APP_ENV=dev`: usa dependencias locales (API, OpenSearch, DynamoDB local, MinIO).
- `APP_ENV=prod`: usa infraestructura AWS real.

Inicio local rapido:

```bash
cp .env.local.example .env.local
docker compose -f docker-compose.local.yml --env-file .env.local up --build
```

docker compose -f docker-compose.local.yml --env-file .env.local down -v
docker compose -f docker-compose.local.yml --env-file .env.local up --build


API FastAPI: http://localhost:8000
OpenSearch: http://localhost:9200
OpenSearch Dashboards: http://localhost:5601
MinIO (API S3): http://localhost:9000
MinIO Console: http://localhost:9001
DynamoDB Local: http://localhost:8001


{
  "url": "https://www.bbva.com.co/",
  "max_pages": 10,
  "timeout": 20
}

{
  "question": "¿Qué servicios ofrece BBVA en Colombia?",
  "domain": "bbva.com.co",
  "top_k": 3
}