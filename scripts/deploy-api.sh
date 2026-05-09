#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR/infrastructure"

terraform apply -var-file=terraform.tfvars -target=module.ecs -auto-approve

echo "API ECS desplegada via Terraform."