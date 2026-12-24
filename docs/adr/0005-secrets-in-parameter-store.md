# ADR 0005: Keep secrets in SSM Parameter Store

| Item    | Value                                                                                                                                                                                                                                                                                                                                                                       |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 1                                                                                                                                                                                                                                                                                                                                          |
| Version | 1.7                                                                                                                                                                                                                                                                                                                                                                         |
| Date    | 24 December 2026                                                                                                                                                                                                                                                                                                                                                            |
| Redmine | #659097, #660635, #659156, #662417, #659214, #664294, #659235, #659243                                                                                                                                                                                                                                                                                                      |
| Changes | **1.1:** version added to the header<br>**1.2:** secret generation, loading and rotation<br>**1.3:** separate DEV secrets and restrict PROD parameter access<br>**1.4:** Grafana admin password added<br>**1.5:** status set to Accepted after approval at Checkpoint 1<br>**1.6:** Databricks token and password change added<br>**1.7:** Runbook section number corrected |

## Context

Must-have 7 forbids secrets in code or images. The AWS guideline names Parameter Store for secrets. The application needs database passwords, a JWT signing key, a Redis password and a Databricks token.

The Checkpoint 2 review identified that DEV and PROD used the same credentials. Each environment needs its own secrets.

## Options

| Option              | For                                           | Against                                          |
| ------------------- | --------------------------------------------- | ------------------------------------------------ |
| Sealed Secrets      | Encrypted secrets in Git                      | Extra controller and key to manage               |
| HashiCorp Vault     | Full secret management                        | Far too heavy for one server                     |
| SSM Parameter Store | Allowed service, encrypted, controlled by IAM | Values must be copied into the cluster at deploy |

## Decision

Store application secrets in SSM Parameter Store using separate paths for DEV and PROD.

| Environment | Parameter path                 |
| ----------- | ------------------------------ |
| PROD        | `/trainee-30243/garighor/`     |
| DEV         | `/trainee-30243/garighor/dev/` |

- Terraform creates ten parameters for each environment in the `storage/` layer (`infra/terraform/storage/parameters.tf`).
- Nine passwords and keys (including the Grafana admin password) are generated independently using ephemeral `random_password` resources and stored as SecureString parameters through the write-only argument `value_wo`. They do not appear in the Terraform plan or state.
- The owner login name is stored as a plain String parameter in each environment.
- `scripts/create-secrets.sh` accepts the parameter path and creates eight Kubernetes Secrets. PROD remains the default path.
- The PROD server role allows only `ssm:GetParameter` on the eleven PROD parameter ARNs: the ten above and `databricks-token`.
- The Databricks token is created in Databricks. Terraform makes the PROD parameter `databricks-token` with a placeholder, and the real value is put in with the AWS CLI (runbook, section 11.6).

## Why

- Matches the AWS guideline and adds no component to the cluster.
- DEV does not need to store or use PROD credentials.
- Passwords can be rotated independently in each environment.
- Restricting the PROD role to its own parameters follows the principle of least privilege.
- Existing PROD deployments remain compatible with the secrets script.

## Consequences

- Kubernetes Secrets are only base64-encoded by default, so the cluster adds its own protection: k3s secrets encryption at rest, an encrypted EBS volume in PROD, no RBAC permission for app service accounts to read Secrets, no service account token in pods, and the PROD Kubernetes API reachable only through SSM on the server.
- AWS-managed keys (`aws/ssm`, `aws/ebs`) are used. No customer-managed KMS key is created.
- PROD secrets are rotated using `secrets_version`. DEV secrets are rotated using `dev_secrets_version`.
- PostgreSQL sets database passwords when its volume is first created. Rotating database passwords also requires updating the database roles, or recreating the volume when DEV data is disposable. The owner account is created once, so its password in the database must be changed too.
- The trainee IAM user retains access to both parameter paths. Separate application credentials do not provide complete IAM isolation for administrative users.
- Gitleaks checks that no secret reaches the repository.
