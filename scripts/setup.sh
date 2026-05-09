#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ ! -f infrastructure/terraform.tfvars ]]; then
  cp infrastructure/terraform.tfvars.example infrastructure/terraform.tfvars
  echo "Se creo infrastructure/terraform.tfvars desde el ejemplo. Editalo antes de aplicar."
fi

cd infrastructure
terraform init
terraform plan -var-file=terraform.tfvars

echo "Si el plan se ve bien, ejecuta:"
echo "cd infrastructure && terraform apply -var-file=terraform.tfvars"
