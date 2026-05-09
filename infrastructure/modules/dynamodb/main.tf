variable "project_name" { type = string }
variable "environment" { type = string }

resource "aws_dynamodb_table" "pipeline_metadata" {
  name         = "${var.project_name}-${var.environment}-pipeline-metadata"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "document_id"

  attribute {
    name = "document_id"
    type = "S"
  }
}

resource "aws_dynamodb_table" "chat_sessions" {
  name         = "${var.project_name}-${var.environment}-chat-sessions"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "session_id"
  range_key    = "message_id"

  attribute {
    name = "session_id"
    type = "S"
  }

  attribute {
    name = "message_id"
    type = "S"
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }
}

output "pipeline_metadata_table_name" { value = aws_dynamodb_table.pipeline_metadata.name }
output "chat_sessions_table_name" { value = aws_dynamodb_table.chat_sessions.name }
output "pipeline_metadata_table_arn" { value = aws_dynamodb_table.pipeline_metadata.arn }
