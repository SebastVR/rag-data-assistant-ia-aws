output "raw_bucket_name" {
  value = module.s3.raw_bucket_name
}

output "processed_bucket_name" {
  value = module.s3.processed_bucket_name
}

output "embeddings_bucket_name" {
  value = module.s3.embeddings_bucket_name
}

output "chat_sessions_table" {
  value = module.dynamodb.chat_sessions_table_name
}

output "pipeline_metadata_table" {
  value = module.dynamodb.pipeline_metadata_table_name
}

output "opensearch_endpoint" {
  value = module.opensearch.endpoint
}

output "stepfunctions_arn" {
  value = module.stepfunctions.state_machine_arn
}

output "ecs_cluster_name" {
  value = module.ecs.cluster_name
}

output "ecs_service_name" {
  value = module.ecs.service_name
}
