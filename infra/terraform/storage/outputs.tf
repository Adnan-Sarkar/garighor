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

output "ci_role_arn" {
  description = "ARN of trainee-30243-garighor-role-ci, used by the GitHub Actions workflow"
  value       = aws_iam_role.ci.arn
}

output "parameter_names" {
  description = "Names of the GariGhor PROD parameters in Parameter Store"
  value       = concat([for parameter in aws_ssm_parameter.secret : parameter.name], [aws_ssm_parameter.owner_username.name])
}

output "dev_parameter_names" {
  description = "Names of the GariGhor DEV parameters in Parameter Store"
  value       = concat([for parameter in aws_ssm_parameter.dev_secret : parameter.name], [aws_ssm_parameter.dev_owner_username.name])
}
