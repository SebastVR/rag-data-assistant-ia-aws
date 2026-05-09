# Terraform en contenedor Docker

Si no tienes Terraform instalado en el host, usa el contenedor oficial.

## Script helper

Se agrego el script:

- `scripts/terraform-container.sh`

## Uso

Desde la raiz de `rag-data-assistant-ia-aws`:

```bash
chmod +x scripts/terraform-container.sh
```

```bash
scripts/terraform-container.sh version
scripts/terraform-container.sh init
scripts/terraform-container.sh plan -var-file=terraform.tfvars
scripts/terraform-container.sh apply -var-file=terraform.tfvars
```

## Requisitos

- Docker instalado
- Credenciales AWS en `~/.aws` (el script las monta en modo lectura)
- Variables opcionales: `AWS_PROFILE`, `AWS_REGION`

## Nota

Este enfoque evita instalar Terraform localmente y mantiene version fija (`1.8.5`) para despliegues reproducibles.
