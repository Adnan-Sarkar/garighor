# ADR 0008: Use GitHub Actions for CI/CD, with Jenkins as fallback

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.3 |
| Date | 10 December 2026 |
| Redmine | #659097, #660635, #659151, #659159 |
| Changes | 1.1: version added to the header; the decision is unchanged; 1.2: CI role approved and created; actions pinned to commit SHAs; 1.3: CI role sends the PROD deploy through SSM Run Command |

## Context

Must-have 4 requires an automatic, tested and security-checked path to PROD with approval and rollback. The pipeline must push images to ECR and start SSM Run Command, so it needs access to AWS. The AWS guideline says access keys must never be shared or put in code, allows only the trainee's own IAM roles, and requires every resource to carry the trainee name prefix and Owner tag. Nothing paid outside the assigned AWS account is allowed.

## Options

| Option | For | Against |
| ------ | --- | ------- |
| GitHub Actions with OIDC | No server to run; free within the included minutes for private repositories (usage stops, never charges, without a payment method); no stored AWS keys; the account-wide IAM OIDC identity provider for `token.actions.githubusercontent.com` already exists in the account (checked on 4 December) | Needs the client's approval for a trainee role, `trainee-30243-garighor-role-ci`, that trusts the shared provider, with the permissions boundary and a trust policy limited to this repository; environment required reviewers are not available for private repositories on this plan, so approval is a separate manual promote workflow; DEV deploy needs a self-hosted runner in the DEV VM |
| GitHub Actions with an access key in GitHub secrets | No trainer dependency | Stores the personal access key at a third party, against the guideline |
| Jenkins on the DEV VM | Free; built-in approval step; known from earlier work; key stays on the engineer's machine | Laptop and VM must be on for builds; polls `main` every 2 minutes because webhooks cannot reach the laptop; plugins must be kept up to date |

## Decision

Use GitHub Actions with OIDC, through the existing identity provider and the trainee role `trainee-30243-garighor-role-ci`, limited to this repository. Jenkins on the DEV VM, with the access key in its credential store, is the fallback if GitHub Actions cannot be used, for example if the CI role is not approved.

## Why

- GitHub Actions needs no server and stores no AWS keys, and its use stays within the free minutes for a private repository.
- Both options give the same stages: tests, lint, Semgrep, gitleaks, Trivy dependency and configuration scans, build, Trivy image scan and SBOM, push to ECR, deploy DEV, approval, deploy PROD with `helm upgrade --rollback-on-failure`.
- Neither option adds cost.

## Consequences

- The client approved the CI role on 8 December. It is created in Terraform in `infra/terraform/storage/iam-ci.tf` (#659151). Its trust policy accepts only GitHub tokens for the `main` branch of this repository, matched by GitHub's subject with the owner and repository IDs, and it may push only to the project ECR repositories. With the PROD deploy (#659159) it also pushes the Helm chart, sends SSM Run Command with the `AWS-RunShellScript` document to the Owner-tagged server only, and reads the command result. The Deploy PROD workflow uses it, and Helm is downloaded and checked against its SHA-256 checksum like Trivy.
- Every third-party action in the workflows is pinned to a full commit SHA. Trivy is downloaded from its release page and checked against its SHA-256 checksum instead of using the Trivy GitHub Actions, whose version tags were hijacked in March 2026.
- If the fallback is used, this record is updated with the reason and the date.
