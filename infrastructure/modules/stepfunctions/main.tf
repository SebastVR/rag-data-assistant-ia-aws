variable "project_name" { type = string }
variable "environment" { type = string }
variable "state_machine_file" { type = string }
variable "chunker_lambda_arn" { type = string }
variable "embedder_lambda_arn" { type = string }
variable "indexer_lambda_arn" { type = string }
variable "pipeline_metadata_table" { type = string }

locals {
  state_machine_definition = templatefile(var.state_machine_file, {
    chunker_lambda_arn      = var.chunker_lambda_arn
    embedder_lambda_arn     = var.embedder_lambda_arn
    indexer_lambda_arn      = var.indexer_lambda_arn
    pipeline_metadata_table = var.pipeline_metadata_table
  })
}

resource "aws_iam_role" "sfn_role" {
  name = "${var.project_name}-${var.environment}-sfn-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Effect = "Allow",
      Principal = { Service = "states.amazonaws.com" },
      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "sfn_full" {
  role       = aws_iam_role.sfn_role.name
  policy_arn = "arn:aws:iam::aws:policy/AdministratorAccess"
}

resource "aws_sfn_state_machine" "pipeline" {
  name       = "${var.project_name}-${var.environment}-rag-pipeline"
  role_arn   = aws_iam_role.sfn_role.arn
  definition = local.state_machine_definition
}

output "state_machine_arn" { value = aws_sfn_state_machine.pipeline.arn }
output "state_machine_name" { value = aws_sfn_state_machine.pipeline.name }
