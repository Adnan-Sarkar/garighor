data "aws_caller_identity" "current" {}

locals {
  account_id      = data.aws_caller_identity.current.account_id
  boundary_arn    = "arn:aws:iam::${local.account_id}:policy/BJIT-ACADEMY-YSD6-DEVOPS-CLOUD-TRAINEES-BOUNDARY"
  backup_bucket   = "${local.name_prefix}-s3-backup"
  data_raw_bucket = "${local.name_prefix}-s3-data-raw"

  prod_parameter_names = [
    "postgres-password",
    "users-db-password",
    "spaces-db-password",
    "sessions-db-password",
    "billing-db-password",
    "redis-password",
    "jwt-secret",
    "owner-password",
    "owner-username",
    "grafana-admin-password",
    "databricks-token",
  ]
}

data "aws_iam_policy_document" "app_trust" {
  statement {
    sid     = "Ec2AssumeRole"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "app" {
  name                 = "${local.name_prefix}-role-app"
  description          = "GariGhor server: ECR pull, backups, parameters, SSM and logs"
  assume_role_policy   = data.aws_iam_policy_document.app_trust.json
  permissions_boundary = local.boundary_arn

  tags = {
    Name = "${local.name_prefix}-role-app"
  }
}

data "aws_iam_policy_document" "app" {
  statement {
    sid       = "EcrLogin"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }

  statement {
    sid = "EcrPull"
    actions = [
      "ecr:BatchCheckLayerAvailability",
      "ecr:BatchGetImage",
      "ecr:GetDownloadUrlForLayer",
    ]
    resources = ["arn:aws:ecr:${var.region}:${local.account_id}:repository/${local.name_prefix}-ecr-*"]
  }

  statement {
    sid       = "BackupList"
    actions   = ["s3:ListBucket"]
    resources = ["arn:aws:s3:::${local.backup_bucket}"]
  }

  statement {
    sid       = "BackupReadWrite"
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["arn:aws:s3:::${local.backup_bucket}/*"]
  }

  # The daily export job only adds files to the raw data bucket; it never deletes them
  statement {
    sid       = "DataRawCheck"
    actions   = ["s3:ListBucket"]
    resources = ["arn:aws:s3:::${local.data_raw_bucket}"]
  }

  statement {
    sid       = "DataRawWrite"
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["arn:aws:s3:::${local.data_raw_bucket}/*"]
  }

  statement {
    sid     = "AppParameters"
    actions = ["ssm:GetParameter"]
    resources = [
      for name in local.prod_parameter_names :
      "arn:aws:ssm:${var.region}:${local.account_id}:parameter/trainee-${var.trainee_id}/${var.project}/${name}"
    ]
  }

  statement {
    sid = "SsmAgent"
    actions = [
      "ssm:UpdateInstanceInformation",
      "ssmmessages:CreateControlChannel",
      "ssmmessages:CreateDataChannel",
      "ssmmessages:OpenControlChannel",
      "ssmmessages:OpenDataChannel",
      "ec2messages:AcknowledgeMessage",
      "ec2messages:DeleteMessage",
      "ec2messages:FailMessage",
      "ec2messages:GetEndpoint",
      "ec2messages:GetMessages",
      "ec2messages:SendReply",
    ]
    resources = ["*"]
  }

  statement {
    sid = "AppLogs"
    actions = [
      "logs:CreateLogStream",
      "logs:DescribeLogStreams",
      "logs:PutLogEvents",
    ]
    resources = ["arn:aws:logs:${var.region}:${local.account_id}:log-group:/trainee-${var.trainee_id}/${var.project}/*"]
  }

  # Alertmanager on the server sends alerts to the alerts topic (ADR 0006)
  statement {
    sid       = "AlertsPublish"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.alerts.arn]
  }
}

resource "aws_iam_role_policy" "app" {
  name   = "${local.name_prefix}-policy-app"
  role   = aws_iam_role.app.id
  policy = data.aws_iam_policy_document.app.json
}

resource "aws_iam_instance_profile" "app" {
  name = "${local.name_prefix}-role-app"
  role = aws_iam_role.app.name

  tags = {
    Name = "${local.name_prefix}-role-app"
  }
}
