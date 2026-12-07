output "bucket_names" {
  description = "S3 bucket name for each role"
  value       = { for role, bucket in aws_s3_bucket.this : role => bucket.bucket }
}

output "bucket_arns" {
  description = "S3 bucket ARN for each role"
  value       = { for role, bucket in aws_s3_bucket.this : role => bucket.arn }
}

output "ecr_repository_urls" {
  description = "ECR repository URL for each service"
  value       = { for service, repo in aws_ecr_repository.this : service => repo.repository_url }
}
