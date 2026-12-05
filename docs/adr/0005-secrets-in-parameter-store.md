# ADR 0005: Keep secrets in SSM Parameter Store

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.1 |
| Date | 5 December 2026 |
| Redmine | #659097, #660635 |
| Changes | 1.1: version added to the header; the decision is unchanged |

## Context

Must-have 7 forbids secrets in code or images. The AWS guideline names Parameter Store for secrets. The application needs database passwords, a JWT signing key, a Redis password and a Databricks token.

## Options

| Option | For | Against |
| ------ | --- | ------- |
| Sealed Secrets | Encrypted secrets in Git | Extra controller and key to manage |
| HashiCorp Vault | Full secret management | Far too heavy for one server |
| SSM Parameter Store | Allowed service, encrypted, controlled by IAM | Values must be copied into the cluster at deploy |

## Decision

Store every secret as a SecureString under `/trainee-30243/garighor/`. At deploy time, read the values and create Kubernetes Secrets.

## Why

- Matches the AWS guideline and adds no component to the cluster.
- Access is limited by IAM to the platform's own parameters.

## Consequences

- Kubernetes Secrets are only base64-encoded by default, so the cluster adds its own protection: k3s secrets encryption at rest, an encrypted EBS volume, no RBAC permission for app service accounts to read Secrets, no service account token in pods, and the Kubernetes API reachable only through SSM on the server.
- All of these use built-in settings and AWS-managed keys (`aws/ssm`, `aws/ebs`), so they add no cost; no customer-managed KMS key is created.
- Rotating a secret means updating the parameter and redeploying.
- gitleaks in the pipeline checks that no secret reaches the repository.
