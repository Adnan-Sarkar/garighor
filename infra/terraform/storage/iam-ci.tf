data "aws_caller_identity" "current" {}

locals {
  account_id   = data.aws_caller_identity.current.account_id
  boundary_arn = "arn:aws:iam::${local.account_id}:policy/BJIT-ACADEMY-YSD6-DEVOPS-CLOUD-TRAINEES-BOUNDARY"
  github_oidc  = "token.actions.githubusercontent.com"

  # Repos created after 15 Jul 2026 get owner@id/repo@id in the GitHub OIDC subject
  ci_subject = "repo:Adnan-Sarkar@66450870/garighor@1479355135:ref:refs/heads/main"
}

data "aws_iam_policy_document" "ci_trust" {
  statement {
    sid     = "GithubMainBranch"
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = ["arn:aws:iam::${local.account_id}:oidc-provider/${local.github_oidc}"]
    }

    condition {
      test     = "StringEquals"
      variable = "${local.github_oidc}:aud"
      values   = ["sts.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "${local.github_oidc}:sub"
      values   = [local.ci_subject]
    }
  }
}

resource "aws_iam_role" "ci" {
  name                 = "${local.name_prefix}-role-ci"
  description          = "GitHub Actions on main: push images and the chart to ECR, deploy PROD through SSM"
  assume_role_policy   = data.aws_iam_policy_document.ci_trust.json
  permissions_boundary = local.boundary_arn

  tags = {
    Name = "${local.name_prefix}-role-ci"
  }
}

data "aws_iam_policy_document" "ci" {
  statement {
    sid       = "EcrLogin"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }

  # Push from GitHub-hosted runners; pull from the DEV VM runner (GetDownloadUrlForLayer)
  statement {
    sid = "EcrPushPull"
    actions = [
      "ecr:BatchCheckLayerAvailability",
      "ecr:BatchGetImage",
      "ecr:CompleteLayerUpload",
      "ecr:DescribeImages",
      "ecr:GetDownloadUrlForLayer",
      "ecr:InitiateLayerUpload",
      "ecr:PutImage",
      "ecr:UploadLayerPart",
    ]
    resources = concat(
      [for repo in aws_ecr_repository.this : repo.arn],
      [aws_ecr_repository.chart.arn]
    )
  }

  # DEV deploy from the runner in the DEV VM: read only the DEV parameters
  statement {
    sid       = "DevParametersRead"
    actions   = ["ssm:GetParameter"]
    resources = ["arn:aws:ssm:${var.region}:${local.account_id}:parameter${local.dev_parameter_path}/*"]
  }

  # PROD deploy (ADR 0003): run AWS-RunShellScript only on our own tagged server
  statement {
    sid       = "DeployCommandOnServer"
    actions   = ["ssm:SendCommand"]
    resources = ["arn:aws:ec2:${var.region}:${local.account_id}:instance/*"]

    condition {
      test     = "StringEquals"
      variable = "ssm:resourceTag/Owner"
      values   = ["trainee-${var.trainee_id}"]
    }
  }

  statement {
    sid       = "DeployCommandDocument"
    actions   = ["ssm:SendCommand"]
    resources = ["arn:aws:ssm:${var.region}::document/AWS-RunShellScript"]
  }

  # Restore PROD: list the backup folders to find the newest complete backup.
  # Folder and file names only; the role cannot read the backup files.
  statement {
    sid       = "BackupFolderList"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.this["backup"].arn]

    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["postgres/*"]
    }
  }

  # These two actions do not support resource-level permissions
  statement {
    sid = "DeployReadResult"
    actions = [
      "ec2:DescribeInstances",
      "ssm:GetCommandInvocation",
    ]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "ci" {
  name   = "${local.name_prefix}-policy-ci"
  role   = aws_iam_role.ci.id
  policy = data.aws_iam_policy_document.ci.json
}
