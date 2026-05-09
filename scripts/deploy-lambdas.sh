#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR/infrastructure"

terraform apply -var-file=terraform.tfvars -target=module.lambda_s3_trigger -target=module.lambda_chunker -target=module.lambda_embedder -target=module.lambda_indexer -auto-approve

echo "Lambdas desplegadas via Terraform."