variable "project_name" { type = string }
variable "environment" { type = string }

resource "aws_s3_bucket" "raw" {
  bucket = "${var.project_name}-${var.environment}-raw"
}

resource "aws_s3_bucket" "processed" {
  bucket = "${var.project_name}-${var.environment}-processed"
}

resource "aws_s3_bucket" "embeddings" {
  bucket = "${var.project_name}-${var.environment}-embeddings"
}

resource "aws_s3_bucket_versioning" "raw" {
  bucket = aws_s3_bucket.raw.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_versioning" "processed" {
  bucket = aws_s3_bucket.processed.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_versioning" "embeddings" {
  bucket = aws_s3_bucket.embeddings.id
  versioning_configuration { status = "Enabled" }
}

output "raw_bucket_name" { value = aws_s3_bucket.raw.id }
output "processed_bucket_name" { value = aws_s3_bucket.processed.id }
output "embeddings_bucket_name" { value = aws_s3_bucket.embeddings.id }
output "raw_bucket_arn" { value = aws_s3_bucket.raw.arn }
