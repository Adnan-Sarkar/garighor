# AWS-managed key by design: no customer-managed KMS key is created (ADR 0005)
#trivy:ignore:AWS-0033
resource "aws_ecr_repository" "this" {
  for_each = var.services

  name                 = "${local.name_prefix}-ecr-${each.key}"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = true

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "KMS"
  }

  tags = {
    Name = "${local.name_prefix}-ecr-${each.key}"
  }
}

resource "aws_ecr_lifecycle_policy" "this" {
  for_each = aws_ecr_repository.this

  repository = each.value.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep only the most recent images"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = var.images_to_keep
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}

# The Helm chart is stored in ECR as an OCI artifact, next to the images (ADR 0003).
# helm push adds the chart name to the path, so the repository name ends in /<chart name>.
#trivy:ignore:AWS-0033
resource "aws_ecr_repository" "chart" {
  name                 = "${local.name_prefix}-ecr-chart/${var.project}"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = true

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "KMS"
  }

  tags = {
    Name = "${local.name_prefix}-ecr-chart"
  }
}

resource "aws_ecr_lifecycle_policy" "chart" {
  repository = aws_ecr_repository.chart.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep only the most recent chart versions"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = var.images_to_keep
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}
