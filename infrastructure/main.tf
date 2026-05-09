terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

module "s3" {
  source = "./modules/s3"

  project_name = var.project_name
  environment  = var.environment
}

module "dynamodb" {
  source = "./modules/dynamodb"

  project_name = var.project_name
  environment  = var.environment
}

module "opensearch" {
  source = "./modules/opensearch"

  project_name       = var.project_name
  environment        = var.environment
  vpc_id             = var.vpc_id
  private_subnet_ids = var.private_subnet_ids
}

module "lambda_s3_trigger" {
  source = "./modules/lambda"

  function_name = "${var.project_name}-${var.environment}-s3-trigger"
  source_dir    = "${path.root}/../lambda/storage/s3_trigger"
  handler       = "handler.lambda_handler"
  runtime       = "python3.12"
  timeout       = 30

  environment_variables = {
    STATE_MACHINE_ARN = module.stepfunctions.state_machine_arn
  }
}

module "lambda_chunker" {
  source = "./modules/lambda"

  function_name = "${var.project_name}-${var.environment}-chunker"
  source_dir    = "${path.root}/../lambda/rag/chunker"
  handler       = "handler.lambda_handler"
  runtime       = "python3.12"
  timeout       = 60

  environment_variables = {
    PROCESSED_BUCKET = module.s3.processed_bucket_name
  }
}

module "lambda_embedder" {
  source = "./modules/lambda"

  function_name = "${var.project_name}-${var.environment}-embedder"
  source_dir    = "${path.root}/../lambda/rag/embedder_sagemaker"
  handler       = "handler.lambda_handler"
  runtime       = "python3.12"
  timeout       = 90

  environment_variables = {
    EMBEDDINGS_BUCKET            = module.s3.embeddings_bucket_name
    USE_BEDROCK                  = tostring(var.use_bedrock)
    BEDROCK_EMBEDDING_MODEL      = var.bedrock_embedding_model
    SAGEMAKER_EMBEDDING_ENDPOINT = var.sagemaker_embedding_endpoint
  }
}

module "lambda_indexer" {
  source = "./modules/lambda"

  function_name = "${var.project_name}-${var.environment}-indexer"
  source_dir    = "${path.root}/../lambda/rag/indexer"
  handler       = "handler.lambda_handler"
  runtime       = "python3.12"
  timeout       = 60

  environment_variables = {
    OPENSEARCH_ENDPOINT = module.opensearch.endpoint
    OPENSEARCH_INDEX    = "rag-documents"
  }
}

module "stepfunctions" {
  source = "./modules/stepfunctions"

  project_name            = var.project_name
  environment             = var.environment
  state_machine_file      = "${path.root}/../stepfunctions/rag_pipeline.asl.json"
  chunker_lambda_arn      = module.lambda_chunker.lambda_arn
  embedder_lambda_arn     = module.lambda_embedder.lambda_arn
  indexer_lambda_arn      = module.lambda_indexer.lambda_arn
  pipeline_metadata_table = module.dynamodb.pipeline_metadata_table_name
}

module "ecs" {
  source = "./modules/ecs"

  project_name             = var.project_name
  environment              = var.environment
  api_image                = var.ecs_api_image
  subnet_ids               = var.ecs_subnet_ids
  security_group_ids       = var.ecs_security_group_ids
  aws_region               = var.aws_region
  opensearch_endpoint      = module.opensearch.endpoint
  opensearch_index         = "rag-documents"
  chat_sessions_table_name = module.dynamodb.chat_sessions_table_name
  use_bedrock              = var.use_bedrock
  bedrock_embedding_model  = var.bedrock_embedding_model
  bedrock_llm_model        = var.bedrock_llm_model
  sagemaker_embedding_ep   = var.sagemaker_embedding_endpoint
  sagemaker_llm_ep         = var.sagemaker_llm_endpoint
}

module "cloudwatch" {
  source = "./modules/cloudwatch"

  project_name       = var.project_name
  environment        = var.environment
  alarm_email        = var.alarm_email
  state_machine_name = module.stepfunctions.state_machine_name
}

module "cloudtrail" {
  source = "./modules/cloudtrail"

  project_name = var.project_name
  environment  = var.environment
}

resource "aws_lambda_permission" "allow_s3_invoke_trigger" {
  statement_id  = "AllowExecutionFromS3"
  action        = "lambda:InvokeFunction"
  function_name = module.lambda_s3_trigger.lambda_name
  principal     = "s3.amazonaws.com"
  source_arn    = module.s3.raw_bucket_arn
}

resource "aws_s3_bucket_notification" "raw_to_trigger" {
  bucket = module.s3.raw_bucket_name

  lambda_function {
    lambda_function_arn = module.lambda_s3_trigger.lambda_arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "scraped/"
    filter_suffix       = ".json"
  }

  depends_on = [aws_lambda_permission.allow_s3_invoke_trigger]
}
