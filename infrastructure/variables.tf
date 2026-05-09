variable "project_name" {
  type    = string
  default = "rag-assistant"
}

variable "environment" {
  type    = string
  default = "prod"
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "alarm_email" {
  type = string
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "private_subnet_ids" {
  type        = list(string)
  description = "Subnets privadas existentes para OpenSearch/ECS."
  default     = []
}

variable "vpc_id" {
  type        = string
  description = "VPC existente para desplegar servicios administrados."
}

variable "ecs_subnet_ids" {
  type = list(string)
}

variable "ecs_security_group_ids" {
  type = list(string)
}

variable "ecs_api_image" {
  type        = string
  description = "Imagen ECR para API FastAPI"
}

variable "sagemaker_embedding_endpoint" {
  type    = string
  default = ""
}

variable "sagemaker_llm_endpoint" {
  type    = string
  default = ""
}

variable "use_bedrock" {
  type    = bool
  default = true
}

variable "bedrock_embedding_model" {
  type    = string
  default = "amazon.titan-embed-text-v1"
}

variable "bedrock_llm_model" {
  type    = string
  default = "anthropic.claude-3-sonnet-20240229-v1:0"
}
