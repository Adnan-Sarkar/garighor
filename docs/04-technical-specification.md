# Technical Specification

| Item     | Value                                                    |
| -------- | -------------------------------------------------------- |
| Project  | GariGhor                                                 |
| Version  | 1.3; the final version is due at Checkpoint 4            |
| Date     | 9 December 2026                                          |
| Author   | Adnan Sarkar (trainee-30243)                             |
| Redmine  | #659097, #660635, #659151, #659154                       |
| Changes  | 1.1: file renamed to 04-technical-specification.md as the Documentation Guideline requires; content unchanged; 1.2: CI role approved and created (sections 7, 12 and 15); 1.3: one Helm chart for the whole application, Mailpit keeps its mail on a persistent volume (sections 5, 6 and 8) |
| Status   | For client review                                        |

## Contents

| Section                                                     | What it covers                                     |
| ----------------------------------------------------------- | -------------------------------------------------- |
| [1. Purpose](#1-purpose)                                    | What this specification covers                     |
| [2. System overview](#2-system-overview)                    | The whole platform on one page                     |
| [3. Application components](#3-application-components)      | Services, languages, ports and data ownership      |
| [4. Interactions](#4-interactions)                          | Calls, events, failure handling and concurrency    |
| [5. Data stores](#5-data-stores)                            | Databases, cache, queue and buckets                |
| [6. Environments](#6-environments)                          | DEV and PROD side by side                          |
| [7. AWS infrastructure](#7-aws-infrastructure)              | Resources, names and tags                          |
| [8. Kubernetes and deployment](#8-kubernetes-and-deployment) | Charts, probes, replicas and rollout              |
| [9. Release pipeline](#9-release-pipeline)                  | From commit to PROD                                |
| [10. Observability](#10-observability)                      | Metrics, logs, alerts and the service level        |
| [11. Backup and recovery](#11-backup-and-recovery)          | Backups, restore and failure tests                 |
| [12. Security](#12-security)                                | Access, secrets and network                        |
| [13. Daily data pipeline](#13-daily-data-pipeline)          | From the gate to the daily report                  |
| [14. Cost controls](#14-cost-controls)                      | How the bill stays low                             |
| [15. Open items](#15-open-items)                            | What v1 leaves to be confirmed                     |

## 1. Purpose

This specification describes how GariGhor is built and run: the application parts, the DEV and PROD platforms, the release path, monitoring, recovery, security and the daily data pipeline. Version 1 is the design submitted for approval at Checkpoint 1. It is updated as the platform is built, and the final version at Checkpoint 4 describes what was actually delivered. Business requirements are in the [BRD](01-brd.md); reasons for each choice are in the [decision records](adr/).

## 2. System overview

![GariGhor architecture](architecture/garighor-architecture.png)

Source: [garighor-architecture.drawio](architecture/garighor-architecture.drawio).

- Caretakers and the owner use the web app in a browser. Traffic reaches the PROD server through the internet gateway on port 80 or 443, and Traefik routes it to the web app and the APIs.
- Code goes from the engineer's laptop to GitHub. The pipeline tests, scans and builds images, pushes them to ECR, deploys to DEV and, after approval, deploys the same images to PROD through SSM Run Command.
- Prometheus, Grafana and Alertmanager watch every part; alerts go to email through SNS. Logs go to CloudWatch Logs.
- An hourly CronJob backs up the databases to S3. A daily CronJob exports the day's data to S3 and pushes it to Databricks, which builds the daily report.

## 3. Application components

| Component        | Language / framework   | Local port | Owns                   | Role                                                        |
| ---------------- | ---------------------- | ---------- | ---------------------- | ----------------------------------------------------------- |
| web              | React (Vite)           | 4173       | Nothing                | Gate screen for caretakers and dashboard for the owner      |
| users-api        | Node.js (Express)      | 3001       | `users_db`             | Sign-in, roles (owner, caretaker), issues signed tokens (JWT) |
| spaces-api       | Node.js (Express)      | 3002       | `spaces_db`            | Capacity and free spaces; takes and frees a space atomically |
| sessions-api     | Python (FastAPI)       | 3003       | `sessions_db`          | Check-in and check-out; one open visit per plate            |
| billing-api      | Python (FastAPI)       | 3004       | `billing_db`           | Tariff, fee calculation, invoices, daily totals             |
| notifier-worker  | Python                 | 3005 (health) | Nothing             | Reads `invoice.paid` from Redis and sends the receipt email |

Every API checks the token issued by users-api; no other service calls users-api on each request. Each API service has its own database and its own database login, so no service can read another service's tables.

## 4. Interactions

### Check-in

```mermaid
sequenceDiagram
    participant G as Gate screen
    participant S as sessions-api
    participant P as spaces-api
    G->>S: Check in plate
    S->>P: Take a space
    P-->>S: Taken (or site full)
    S->>S: Save the visit
    alt Saving the visit fails
        S->>P: Free the space
    end
    S-->>G: Visit started (or clear error)
```

### Check-out and receipt

```mermaid
sequenceDiagram
    participant G as Gate screen
    participant S as sessions-api
    participant B as billing-api
    participant P as spaces-api
    participant R as Redis stream
    participant N as notifier-worker
    G->>S: Check out plate
    S->>B: Create invoice
    B-->>S: Fee
    S->>P: Free the space
    S-->>G: Fee to collect
    B->>R: invoice.paid (only when an email was given)
    R->>N: Read event
    N->>N: Send receipt to Mailpit
```

### Rules that keep the gate correct

| Rule                                                        | How it is enforced                                                          | BRD          |
| ----------------------------------------------------------- | --------------------------------------------------------------------------- | ------------ |
| The free count never goes below zero or above capacity      | spaces-api takes a space with one atomic update that succeeds only while spaces are free | BR-01, FR-06 |
| A plate can have only one open visit                        | Enforced by sessions-api in its database                                     | BR-02, FR-07 |
| A failed check-in gives the space back                      | sessions-api frees the space if saving the visit fails                       | BR-07        |
| Receipts never slow the gate                                | billing-api only adds an event to the Redis stream; the worker sends the email | FR-14      |
| Another part being down does not lose a space               | Calls between services use a 2-second timeout and one retry, then the gate shows a clear error | FR-10 |

These rules are covered by the service tests and were exercised with the gate simulator under concurrent load at Checkpoint 1.

## 5. Data stores

| Store                         | Used for                                               | DEV              | PROD                                        | Retention                     |
| ----------------------------- | ------------------------------------------------------ | ---------------- | ------------------------------------------- | ----------------------------- |
| Postgres (one instance)       | `users_db`, `spaces_db`, `sessions_db`, `billing_db`, each with its own login | In the DEV cluster | In the PROD cluster, on the server's EBS volume | Until handover          |
| Redis                         | `invoice.paid` stream for receipts                     | In the DEV cluster | In the PROD cluster                        | Until handover                |
| Mailpit                       | Test inbox for receipts                                 | In the DEV cluster | In the PROD cluster                        | On a persistent volume, until handover |
| S3 `trainee-30243-garighor-s3-iac-state` | Terraform state                              | —                | S3                                          | Until handover                |
| S3 `trainee-30243-garighor-s3-backup`   | Hourly database backups                       | MinIO            | S3                                          | Kept for the project          |
| S3 `trainee-30243-garighor-s3-data-raw` | Raw daily export, `<entity>/date=YYYY-MM-DD/`, never edited | MinIO | S3                                      | Kept for the project          |

## 6. Environments

| Aspect        | DEV                                                   | PROD                                                       |
| ------------- | ----------------------------------------------------- | ---------------------------------------------------------- |
| Where         | Vagrant VM on the engineer's laptop                   | One EC2 t3a.medium, 30 GB gp3, in the assigned region       |
| Kubernetes    | k3s, single node                                      | k3s, single node                                           |
| Built from    | Vagrantfile and the shared k3s install script         | Terraform and the same k3s install script in user data     |
| Charts        | Same Helm chart, DEV values                           | Same Helm chart, PROD values                               |
| Object storage | MinIO                                                | S3                                                         |
| Images        | Same images as PROD, from ECR                         | From ECR                                                   |
| Access        | Local                                                 | Users on 80/443; administration through SSM Session Manager only |
| Hours         | When the engineer works                               | Monday to Friday, 09:00 to 19:00 Asia/Dhaka                 |

## 7. AWS infrastructure

All resources are created by Terraform, in one region, with names `trainee-30243-garighor-<type>-<role>[-<nn>]` and five tags set once as provider default tags: `Name`, `Owner=trainee-30243`, `Project=garighor`, `Environment=prod`, `CostCenter=bjit-academy-ysd6-devops-cloud-final-project`. Nothing is created in the console.

| Resource                  | Name                                         | Notes                                                        |
| ------------------------- | -------------------------------------------- | ------------------------------------------------------------ |
| VPC                       | `trainee-30243-garighor-vpc-main`            | One public subnet; no NAT gateway                             |
| Subnet                    | `trainee-30243-garighor-subnet-public-a`      | Server gets a public IP at each start (no Elastic IP)        |
| Security group            | `trainee-30243-garighor-sg-app`              | Inbound 80 and 443 only; no SSH                              |
| EC2 instance              | `trainee-30243-garighor-ec2-app-01`          | t3a.medium, gp3 30 GB, k3s from user data                     |
| IAM role (instance)       | `trainee-30243-garighor-role-app`            | Permissions boundary `BJIT-ACADEMY-YSD6-DEVOPS-CLOUD-TRAINEES-BOUNDARY`; ECR pull, backup bucket, application parameters, SSM, CloudWatch Logs, assume the export role |
| IAM role (export job)     | `trainee-30243-garighor-role-export`         | Same boundary; write to the raw data bucket and read the Databricks token only; assumed by the export job |
| IAM role (CI)             | `trainee-30243-garighor-role-ci`             | Same boundary; trusted only by GitHub Actions on the `main` branch of this repository (OIDC); push to the project ECR repositories; SSM Run Command is added with the PROD deploy |
| IAM role (scheduler)      | `trainee-30243-garighor-role-scheduler`      | Same boundary; start and stop the one EC2 instance only       |
| ECR repositories          | `trainee-30243-garighor-ecr-<service>`       | One per image; scan on push                                  |
| S3 buckets                | `-s3-iac-state`, `-s3-backup`, `-s3-data-raw` | Private, encrypted, public access blocked                     |
| Parameter Store           | `/trainee-30243/garighor/<name>`             | Database passwords, JWT key, Redis password, Databricks token |
| CloudWatch                | Log groups `/trainee-30243/garighor/<part>`; EC2 status-check alarm | Logs kept 7 days                         |
| SNS topic                 | `trainee-30243-garighor-sns-alerts`          | Email subscription for alerts                                |
| EventBridge Scheduler     | `trainee-30243-garighor-schedule-start`, `-stop` | Start 09:00, stop 19:00, working days                    |

## 8. Kubernetes and deployment

- One Helm chart, `infra/helm/garighor`, deploys all parts and data stores as one release; DEV and PROD differ only in their values files.
- Every pod has CPU and memory requests and limits, a readiness probe and a liveness probe, and runs as a non-root user.
- Stateless services run two replicas in PROD so a single pod failure does not stop the gate.
- Traefik, bundled with k3s, is the ingress: `/` goes to the web app and `/api/*` to the services.
- Secrets are read from Parameter Store at deploy time and created as Kubernetes Secrets, encrypted at rest by k3s secrets encryption on an encrypted disk. Only the pod that needs a Secret receives it; app service accounts cannot read Secrets, and the Kubernetes API is reachable only from the server through SSM. Secrets are never stored in the repository or in images.
- PROD deploys run `helm upgrade --atomic` through SSM Run Command, so a release that does not become healthy is rolled back automatically. `helm rollback` returns to a previous release on demand.
- NetworkPolicies allow only the connections shown in section 4.

## 9. Release pipeline

| Stage            | What happens                                                                    | Fails the run when                  |
| ---------------- | ------------------------------------------------------------------------------- | ----------------------------------- |
| Unit tests       | Service tests for every changed part                                            | Any test fails                      |
| Lint             | ESLint for the web app, ruff for the Python services                            | Any rule is broken                  |
| Code scan (SAST) | Semgrep over the source code                                                    | A blocking security finding         |
| Secret scan      | gitleaks over the change                                                        | A secret is found                   |
| Dependency scan  | `trivy fs` over the npm and Python dependency files                                    | A fixable HIGH or CRITICAL finding  |
| Configuration scan | `trivy config` over Dockerfiles, Terraform and Helm charts                    | A HIGH or CRITICAL misconfiguration |
| Build            | Container image per changed part, tagged with the commit SHA                    | The build fails                     |
| Image scan       | `trivy image` on each image                                                     | A fixable HIGH or CRITICAL finding  |
| SBOM             | `trivy image --format cyclonedx`, stored with the pipeline run                  | —                                   |
| Push             | Images pushed to ECR                                                             | —                                   |
| Deploy DEV       | Helm upgrade in the DEV cluster                                                  | Pods do not become Ready            |
| Approve          | Manual approval before PROD                                                      | Not approved                        |
| Deploy PROD      | The same image digests deployed with `helm upgrade --atomic` through SSM Run Command | Pods do not become Ready (automatic rollback) |

The pipeline runs on GitHub Actions, with OIDC access to AWS through the role `trainee-30243-garighor-role-ci`, and a self-hosted runner in the DEV VM for the DEV deploy. If GitHub Actions cannot be used, Jenkins on the DEV VM runs the same stages as a fallback. See [ADR 0008](adr/0008-ci-cd-tool.md).

## 10. Observability

| Need                     | How                                                                                          |
| ------------------------ | -------------------------------------------------------------------------------------------- |
| Health of every part     | Prometheus scrapes every service and the cluster; Grafana dashboards are stored as code       |
| Alerts                   | Alertmanager sends to SNS, which emails the engineer; a pod kill must trigger an alert         |
| Server down              | CloudWatch alarm on the EC2 status check, sent to the same SNS topic                          |
| Logs                     | Container logs sent to CloudWatch Logs, kept 7 days                                           |
| Service level (SLO)      | 99.5% of check-ins and check-outs succeed in under 1 second during working hours, measured from request metrics |
| Access to Grafana        | SSM Session Manager port forwarding; Grafana is not exposed publicly                          |

## 11. Backup and recovery

| Item                   | Design                                                                                    |
| ---------------------- | ----------------------------------------------------------------------------------------- |
| Backups                | `pg_dump` of all four databases to the backup bucket every hour on the hour (Asia/Dhaka) while the server is running |
| Recovery point (RPO)   | Target 1 hour                                                                              |
| Recovery time (RTO)    | Target under 30 minutes, measured in the restore drill                                     |
| Restore drill          | Restore a backup into a clean database and check the figures against the source            |
| Failure tests          | Kill a service pod, stop Postgres, reboot the server; each result recorded in the Recovery Plan and Test Report |
| Full rebuild           | Terraform recreates the server; k3s installs from user data; Helm redeploys; data restored from the latest backup |

## 12. Security

| Area            | Control                                                                                     |
| --------------- | ------------------------------------------------------------------------------------------- |
| Secrets         | Parameter Store SecureString (AWS-managed key `aws/ssm`); gitleaks in the pipeline; `.env` files are not committed |
| Secrets in the cluster | k3s secrets encryption at rest (`--secrets-encryption`, checked with `k3s secrets-encrypt status`); each pod mounts only its own Secret; app service accounts have no RBAC permission to read Secrets; `automountServiceAccountToken: false` |
| Kubernetes API  | Port 6443 not open in the security group; `kubectl` only on the server through SSM; kubeconfig readable by root only (`0600`) |
| Server          | EBS volume encrypted (AWS-managed key `aws/ebs`); IMDSv2 required with hop limit 1, so ordinary pods cannot use the server's IAM role; only the backup, export and log-forwarding pods, which need AWS, reach it through host networking |
| Access to AWS   | Personal IAM user with MFA; roles carry the trainee permissions boundary and only the permissions they need |
| Server access   | No SSH and no port 22; administration through SSM Session Manager                           |
| Network         | Inbound 80 and 443 only; NetworkPolicies inside the cluster; databases and Redis not exposed  |
| Supply chain    | Semgrep code scan, Trivy dependency, configuration and image scans, an SBOM per image, ECR scan on push; images run as non-root users; GitHub Actions pinned to full commit SHAs and the Trivy download checked against its SHA-256 checksum |
| Identifiers in code | The AWS account ID, role ARN and ECR address in the workflow, and the GitHub owner and repository IDs in the CI role trust policy, are identifiers, not credentials; the CI role accepts only GitHub tokens for this repository's `main` branch, and no AWS access keys are stored anywhere |
| Application     | Signed tokens with roles; owner-only actions refused for caretakers                          |
| Personal data   | Driver emails are used only for receipts; plates are hashed and emails dropped before the report |

## 13. Daily data pipeline

| Step       | What happens                                                                                     | Where                          |
| ---------- | ------------------------------------------------------------------------------------------------ | ------------------------------ |
| Extract    | Export CronJob at 18:00 reads records changed since the last run (by `updated_at`) with read-only logins, using its own role `trainee-30243-garighor-role-export` | PROD cluster |
| Keep raw   | Files written unchanged to `trainee-30243-garighor-s3-data-raw/<entity>/date=YYYY-MM-DD/`, never edited or deleted | S3 |
| Send       | The same files uploaded to a Unity Catalog volume through the Databricks Files API                | Databricks Free Edition        |
| Clean      | Bronze to silver: types fixed, duplicates removed, plate hashed, email dropped; MERGE on business keys | Databricks job           |
| Check      | Not empty, no duplicates, required fields present, sensible values, totals match the source       | Databricks job                 |
| Report     | Gold tables with the RP-01 to RP-05 figures; AI/BI dashboard                                     | Databricks                     |
| Alert      | Job failure email with the day, the step and the reason                                          | Databricks                     |

The job takes the date as a parameter, so any day can be re-run or back-filled without duplicates, and silver and gold can be rebuilt from raw. Jobs, tables and the dashboard are defined in the repository as a Databricks Asset Bundle. The Databricks token is stored in Parameter Store at `/trainee-30243/garighor/databricks-token`.

## 14. Cost controls

- EventBridge Scheduler stops the server at 19:00 and starts it at 09:00 on working days; the platform comes back healthy without manual steps.
- The server is stopped before weekends and holidays, and each stop is recorded in Redmine.
- Logs are kept for 7 days; no NAT gateway, load balancer or Elastic IP.
- Cost Explorer is checked twice a week; the Cost Report gives the current and monthly cost.
- All resources are destroyed at handover.

## 15. Open items

| Item                                                    | Status                                    |
| ------------------------------------------------------- | ----------------------------------------- |
| CI role `trainee-30243-garighor-role-ci` for GitHub Actions | Closed: approved by the client on 8 December and created in Terraform (#659151) |
| Memory requests and limits per pod                      | Measured in Week 2                        |
| Log forwarder for CloudWatch Logs                       | Chosen in WBS 2.4.4                        |
