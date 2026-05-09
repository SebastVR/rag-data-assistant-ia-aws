variable "project_name" { type = string }
variable "environment" { type = string }
variable "api_image" { type = string }
variable "subnet_ids" { type = list(string) }
variable "security_group_ids" { type = list(string) }
variable "aws_region" { type = string }
variable "opensearch_endpoint" { type = string }
variable "opensearch_index" { type = string }
variable "chat_sessions_table_name" { type = string }
variable "use_bedrock" { type = bool }
variable "bedrock_embedding_model" { type = string }
variable "bedrock_llm_model" { type = string }
variable "sagemaker_embedding_ep" { type = string }
variable "sagemaker_llm_ep" { type = string }

resource "aws_ecs_cluster" "this" {
  name = "${var.project_name}-${var.environment}-cluster"
}

resource "aws_iam_role" "task_execution_role" {
  name = "${var.project_name}-${var.environment}-ecs-execution-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Effect = "Allow",
      Principal = { Service = "ecs-tasks.amazonaws.com" },
      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.task_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy_attachment" "execution_admin" {
  role       = aws_iam_role.task_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/AdministratorAccess"
}

resource "aws_ecs_task_definition" "api" {
  family                   = "${var.project_name}-${var.environment}-api"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "512"
  memory                   = "1024"
  execution_role_arn       = aws_iam_role.task_execution_role.arn
  task_role_arn            = aws_iam_role.task_execution_role.arn

  container_definitions = jsonencode([
    {
      name      = "api",
      image     = var.api_image,
      essential = true,
      portMappings = [{ containerPort = 8000, protocol = "tcp" }],
      environment = [
        { name = "AWS_REGION", value = var.aws_region },
        { name = "OPENSEARCH_ENDPOINT", value = var.opensearch_endpoint },
        { name = "OPENSEARCH_INDEX", value = var.opensearch_index },
        { name = "DYNAMODB_SESSIONS_TABLE", value = var.chat_sessions_table_name },
        { name = "USE_BEDROCK", value = tostring(var.use_bedrock) },
        { name = "BEDROCK_EMBEDDING_MODEL", value = var.bedrock_embedding_model },
        { name = "BEDROCK_LLM_MODEL", value = var.bedrock_llm_model },
        { name = "SAGEMAKER_EMBEDDING_ENDPOINT", value = var.sagemaker_embedding_ep },
        { name = "SAGEMAKER_LLM_ENDPOINT", value = var.sagemaker_llm_ep }
      ]
    }
  ])
}

resource "aws_ecs_service" "api" {
  name            = "${var.project_name}-${var.environment}-api"
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.api.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = var.subnet_ids
    security_groups  = var.security_group_ids
    assign_public_ip = false
  }
}

output "cluster_name" { value = aws_ecs_cluster.this.name }
output "service_name" { value = aws_ecs_service.api.name }
