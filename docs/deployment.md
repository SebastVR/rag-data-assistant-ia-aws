# Despliegue Paso a Paso

Esta guia muestra los comandos exactos para levantar `rag-data-assistant-ia-aws` desde cero.

## 1. Prerrequisitos

Debes tener instalado:

- Docker
- AWS CLI
- Credenciales AWS configuradas

Verifica:

```bash
docker --version
aws --version
aws sts get-caller-identity
```

## 2. Entrar al proyecto

```bash
cd /home/integral/DevUser/rag-data-assistant-ia-aws
```

## 3. Preparar variables de Terraform

Si no existe `terraform.tfvars`, crearlo desde el ejemplo:

```bash
cp infrastructure/terraform.tfvars.example infrastructure/terraform.tfvars
```

Editar archivo:

```bash
nano infrastructure/terraform.tfvars
```

Campos minimos que debes ajustar con valores reales:

- `alarm_email`
- `vpc_id`
- `private_subnet_ids`
- `ecs_subnet_ids`
- `ecs_security_group_ids`
- `ecs_api_image`

## 4. Inicializar Terraform (en contenedor)

```bash
scripts/terraform-container.sh init
```

## 5. Validar plan

```bash
scripts/terraform-container.sh plan -var-file=terraform.tfvars
```

Si el plan esta correcto, continuar.

## 6. Aplicar infraestructura

```bash
scripts/terraform-container.sh apply -var-file=terraform.tfvars
```

## 7. Obtener outputs utiles

```bash
scripts/terraform-container.sh output
```

Outputs clave:

- `raw_bucket_name`
- `processed_bucket_name`
- `embeddings_bucket_name`
- `stepfunctions_arn`
- `opensearch_endpoint`

## 8. Probar pipeline de ingestion

Sube un JSON al bucket raw en el prefijo `scraped/` para disparar el flujo:

```bash
aws s3 cp test.json s3://<raw_bucket_name>/scraped/test.json
```

## 9. Verificar ejecucion de Step Functions

```bash
aws stepfunctions list-executions \
  --state-machine-arn <stepfunctions_arn> \
  --max-results 5
```

## 10. Revisar logs de Lambdas

```bash
aws logs tail /aws/lambda/rag-assistant-prod-s3-trigger --follow
aws logs tail /aws/lambda/rag-assistant-prod-chunker --follow
aws logs tail /aws/lambda/rag-assistant-prod-embedder --follow
aws logs tail /aws/lambda/rag-assistant-prod-indexer --follow
```

## 11. Consultar la API (ECS FastAPI)

Cuando el servicio ECS este estable y tengas endpoint publico (ALB o API Gateway), prueba:

```bash
curl -X POST "https://<api-endpoint>/api/v1/rag/query" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Que productos de credito ofrece el banco?",
    "top_k": 5,
    "use_rerank": true
  }'
```

## 12. Monitoreo rapido

CloudWatch Dashboard:

- `rag-assistant-prod-dashboard`

Estado ECS:

```bash
aws ecs describe-services \
  --cluster rag-assistant-prod-cluster \
  --services rag-assistant-prod-api
```

## 13. Destruir recursos (cuando necesites limpiar)

```bash
scripts/terraform-container.sh destroy -var-file=terraform.tfvars
```

## Comandos de uso frecuente

```bash
# Re-plan
scripts/terraform-container.sh plan -var-file=terraform.tfvars

# Re-apply
scripts/terraform-container.sh apply -var-file=terraform.tfvars

# Ver estado
scripts/terraform-container.sh show

# Ver resources
scripts/terraform-container.sh state list
```
