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
  description          = "GitHub Actions on main: build and push images to ECR"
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

  statement {
    sid = "EcrPush"
    actions = [
      "ecr:BatchCheckLayerAvailability",
      "ecr:BatchGetImage",
      "ecr:CompleteLayerUpload",
      "ecr:DescribeImages",
      "ecr:InitiateLayerUpload",
      "ecr:PutImage",
      "ecr:UploadLayerPart",
    ]
    resources = [for repo in aws_ecr_repository.this : repo.arn]
  }
}

resource "aws_iam_role_policy" "ci" {
  name   = "${local.name_prefix}-policy-ci"
  role   = aws_iam_role.ci.id
  policy = data.aws_iam_policy_document.ci.json
}
