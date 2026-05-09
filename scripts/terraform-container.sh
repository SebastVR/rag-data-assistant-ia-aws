#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
INFRA_DIR="$ROOT_DIR/infrastructure"

if [[ ! -d "$INFRA_DIR" ]]; then
  echo "No se encontro el directorio infrastructure en: $INFRA_DIR"
  exit 1
fi

if [[ $# -eq 0 ]]; then
  echo "Uso: scripts/terraform-container.sh <comando terraform>"
  echo "Ejemplos:"
  echo "  scripts/terraform-container.sh version"
  echo "  scripts/terraform-container.sh init"
  echo "  scripts/terraform-container.sh plan -var-file=terraform.tfvars"
  echo "  scripts/terraform-container.sh apply -var-file=terraform.tfvars"
  exit 1
fi

docker run --rm -it \
  -v "$ROOT_DIR:/workspace" \
  -w /workspace/infrastructure \
  -e AWS_PROFILE \
  -e AWS_REGION \
  -e AWS_DEFAULT_REGION \
  -v "$HOME/.aws:/root/.aws:ro" \
  hashicorp/terraform:1.8.5 "$@"
