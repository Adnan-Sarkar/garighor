# CloudWatch log groups, one per part, including Prometheus and Alertmanager,
# which have no image of their own in ECR (ADR 0006).
# Fluent Bit on the PROD server sends the container logs of each part to its own group.
# They live in the storage layer, so rebuilding the platform layer keeps the logs.
# The server role can only write into these groups; it cannot create them.

locals {
  # AWS Guideline: logs are kept for 7 days
  log_retention_days = 7
}

# Encrypted with the CloudWatch Logs service key: the trainee boundary allows
# no KMS actions, so a customer managed key cannot be used.
#trivy:ignore:AWS-0017
resource "aws_cloudwatch_log_group" "this" { # nosemgrep: terraform.aws.security.aws-cloudwatch-log-group-unencrypted.aws-cloudwatch-log-group-unencrypted
  for_each = setunion(var.services, ["prometheus", "alertmanager"])

  name              = "/trainee-${var.trainee_id}/${var.project}/${each.key}"
  retention_in_days = local.log_retention_days

  tags = { Name = "/trainee-${var.trainee_id}/${var.project}/${each.key}" }
}
