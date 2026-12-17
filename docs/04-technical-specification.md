# Technical Specification

| Item    | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Project | GariGhor                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Version | 1.19; the final version is due at Checkpoint 4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Date    | 17 December 2026                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| Author  | Adnan Sarkar (trainee-30243)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Redmine | #659097, #660635, #659151, #659154, #659156, #659159, #659160, #659161, #659164, #659169, #662417, #662419, #659210, #659211, #659214, #659212                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Changes | 1.1: file renamed to 04-technical-specification.md as the Documentation Guideline requires; content unchanged; 1.2: CI role approved and created (sections 7, 12 and 15); 1.3: one Helm chart for the whole application, Mailpit keeps its mail on a persistent volume (sections 5, 6 and 8); 1.4: secrets generated by Terraform in Parameter Store and loaded into the cluster by `scripts/create-secrets.sh` (sections 7, 8 and 12); 1.5: Helm chart stored in ECR, PROD deploy sent by the CI role through SSM Run Command with Helm 4 `--rollback-on-failure` (sections 7, 8, 9 and 12); 1.6: CloudWatch log groups in the storage layer, Fluent Bit sends the container logs, NetworkPolicies set in the chart values (sections 7, 8, 10, 12 and 15); 1.7: server start and stop schedules in a tagged schedule group in `platform/`, with one-time stops on weekday holidays (sections 7 and 14); 1.8: hourly backup CronJob in the Helm chart, PROD only (sections 11 and 12); 1.9: schedule group moved to `storage/` (section 7); 1.10: separate DEV secrets with independent rotation, and the PROD server role limited to the PROD parameters (sections 6, 7, 8 and 12); 1.11: Restore PROD workflow for database recovery after a fresh platform rebuild, with safety checks, retry procedure and recovery limitations (section 11); 1.12: sequential application startup during PROD recovery, final readiness checks, revised execution timeouts and first recovery drill findings (section 11); 1.13: successful automated recovery retest, preliminary recovery measurements, SSM connectivity findings and W4 recovery verification plan (section 11); 1.14: CI gates run on every pull request and every push to `main`, images are built only after all gates pass, and `main` requires the gates before a merge (section 9); 1.15: every push to `main` is deployed to DEV by a self-hosted runner in the DEV VM and checked end to end, unchanged images get the commit tag without a rebuild, and PROD is updated only by the Promote to PROD workflow with an approval box; the secret scan covers only the history of the checked-out commit (sections 7, 9 and 11); 1.16: Prometheus, Alertmanager and Grafana in the Helm chart, alerts to SNS through the server role, Grafana admin password in Parameter Store, log groups for Prometheus, Alertmanager and Grafana, recovery mode starts without monitoring, server memory measured (sections 7, 10, 11, 12 and 15); 1.17: Grafana liveness check on `/healthz` with a longer timeout, and Grafana memory request and limit raised, after a liveness restart on PROD (sections 10 and 15); 1.18: each part deployed by image digest with no release-specific pod labels, so a release restarts only the parts that changed; rolling updates keep the old pod until the new one is Ready; startup and liveness probes allow for a server that has run out of CPU credits (sections 8 and 9); 1.19: every startup probe waits 5 seconds for an answer, and the PROD deploy command may run for 60 minutes, so an automatic rollback is never cut off (section 8) |
| Status  | For client review                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |

## Contents

| Section                                                      | What it covers                                  |
| ------------------------------------------------------------ | ----------------------------------------------- |
| [1. Purpose](#1-purpose)                                     | What this specification covers                  |
| [2. System overview](#2-system-overview)                     | The whole platform on one page                  |
| [3. Application components](#3-application-components)       | Services, languages, ports and data ownership   |
| [4. Interactions](#4-interactions)                           | Calls, events, failure handling and concurrency |
| [5. Data stores](#5-data-stores)                             | Databases, cache, queue and buckets             |
| [6. Environments](#6-environments)                           | DEV and PROD side by side                       |
| [7. AWS infrastructure](#7-aws-infrastructure)               | Resources, names and tags                       |
| [8. Kubernetes and deployment](#8-kubernetes-and-deployment) | Charts, probes, replicas and rollout            |
| [9. Release pipeline](#9-release-pipeline)                   | From commit to PROD                             |
| [10. Observability](#10-observability)                       | Metrics, logs, alerts and the service level     |
| [11. Backup and recovery](#11-backup-and-recovery)           | Backups, restore and failure tests              |
| [12. Security](#12-security)                                 | Access, secrets and network                     |
| [13. Daily data pipeline](#13-daily-data-pipeline)           | From the gate to the daily report               |
| [14. Cost controls](#14-cost-controls)                       | How the bill stays low                          |
| [15. Open items](#15-open-items)                             | What v1 leaves to be confirmed                  |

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

| Component       | Language / framework | Local port    | Owns          | Role                                                          |
| --------------- | -------------------- | ------------- | ------------- | ------------------------------------------------------------- |
| web             | React (Vite)         | 4173          | Nothing       | Gate screen for caretakers and dashboard for the owner        |
| users-api       | Node.js (Express)    | 3001          | `users_db`    | Sign-in, roles (owner, caretaker), issues signed tokens (JWT) |
| spaces-api      | Node.js (Express)    | 3002          | `spaces_db`   | Capacity and free spaces; takes and frees a space atomically  |
| sessions-api    | Python (FastAPI)     | 3003          | `sessions_db` | Check-in and check-out; one open visit per plate              |
| billing-api     | Python (FastAPI)     | 3004          | `billing_db`  | Tariff, fee calculation, invoices, daily totals               |
| notifier-worker | Python               | 3005 (health) | Nothing       | Reads `invoice.paid` from Redis and sends the receipt email   |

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

| Rule                                                   | How it is enforced                                                                             | BRD          |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------- | ------------ |
| The free count never goes below zero or above capacity | spaces-api takes a space with one atomic update that succeeds only while spaces are free       | BR-01, FR-06 |
| A plate can have only one open visit                   | Enforced by sessions-api in its database                                                       | BR-02, FR-07 |
| A failed check-in gives the space back                 | sessions-api frees the space if saving the visit fails                                         | BR-07        |
| Receipts never slow the gate                           | billing-api only adds an event to the Redis stream; the worker sends the email                 | FR-14        |
| Another part being down does not lose a space          | Calls between services use a 2-second timeout and one retry, then the gate shows a clear error | FR-10        |

These rules are covered by the service tests and were exercised with the gate simulator under concurrent load at Checkpoint 1.

## 5. Data stores

| Store                                    | Used for                                                                      | DEV                | PROD                                            | Retention                              |
| ---------------------------------------- | ----------------------------------------------------------------------------- | ------------------ | ----------------------------------------------- | -------------------------------------- |
| Postgres (one instance)                  | `users_db`, `spaces_db`, `sessions_db`, `billing_db`, each with its own login | In the DEV cluster | In the PROD cluster, on the server's EBS volume | Until handover                         |
| Redis                                    | `invoice.paid` stream for receipts                                            | In the DEV cluster | In the PROD cluster                             | Until handover                         |
| Mailpit                                  | Test inbox for receipts                                                       | In the DEV cluster | In the PROD cluster                             | On a persistent volume, until handover |
| S3 `trainee-30243-garighor-s3-iac-state` | Terraform state                                                               | —                  | S3                                              | Until handover                         |
| S3 `trainee-30243-garighor-s3-backup`    | Hourly database backups                                                       | MinIO              | S3                                              | Kept for the project                   |
| S3 `trainee-30243-garighor-s3-data-raw`  | Raw daily export, `<entity>/date=YYYY-MM-DD/`, never edited                   | MinIO              | S3                                              | Kept for the project                   |

## 6. Environments

| Aspect         | DEV                                            | PROD                                                             |
| -------------- | ---------------------------------------------- | ---------------------------------------------------------------- |
| Where          | Vagrant VM on the engineer's laptop            | One EC2 t3a.medium, 30 GB gp3, in the assigned region            |
| Kubernetes     | k3s, single node                               | k3s, single node                                                 |
| Built from     | Vagrantfile and the shared k3s install script  | Terraform and the same k3s install script in user data           |
| Charts         | Same Helm chart, DEV values                    | Same Helm chart, PROD values                                     |
| Object storage | MinIO                                          | S3                                                               |
| Images         | Same images as PROD, from ECR                  | From ECR                                                         |
| Secrets        | Parameter Store `/trainee-30243/garighor/dev/` | Parameter Store `/trainee-30243/garighor/`                       |
| Access         | Local                                          | Users on 80/443; administration through SSM Session Manager only |
| Hours          | When the engineer works                        | Monday to Friday, 09:00 to 19:00 Asia/Dhaka                      |

## 7. AWS infrastructure

All resources are created by Terraform, in one region, with names `trainee-30243-garighor-<type>-<role>[-<nn>]` and five tags set once as provider default tags: `Name`, `Owner=trainee-30243`, `Project=garighor`, `Environment=prod`, `CostCenter=bjit-academy-ysd6-devops-cloud-final-project`. Nothing is created in the console.

| Resource              | Name                                                                                                                            | Notes                                                                                                                                                                                                                                                                                                                                                       |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| VPC                   | `trainee-30243-garighor-vpc-main`                                                                                               | One public subnet; no NAT gateway                                                                                                                                                                                                                                                                                                                           |
| Subnet                | `trainee-30243-garighor-subnet-public-a`                                                                                        | Server gets a public IP at each start (no Elastic IP)                                                                                                                                                                                                                                                                                                       |
| Security group        | `trainee-30243-garighor-sg-app`                                                                                                 | Inbound 80 and 443 only; no SSH                                                                                                                                                                                                                                                                                                                             |
| EC2 instance          | `trainee-30243-garighor-ec2-app-01`                                                                                             | t3a.medium, gp3 30 GB, k3s from user data                                                                                                                                                                                                                                                                                                                   |
| IAM role (instance)   | `trainee-30243-garighor-role-app`                                                                                               | Permissions boundary `BJIT-ACADEMY-YSD6-DEVOPS-CLOUD-TRAINEES-BOUNDARY`; ECR pull, backup bucket, `ssm:GetParameter` on the ten PROD parameter ARNs only, SSM agent, CloudWatch Logs, `sns:Publish` on the alerts topic only; no access to the DEV parameters                                                                                               |
| IAM role (export job) | `trainee-30243-garighor-role-export`                                                                                            | Same boundary; write to the raw data bucket and read the Databricks token only; assumed by the export job                                                                                                                                                                                                                                                   |
| IAM role (CI)         | `trainee-30243-garighor-role-ci`                                                                                                | Same boundary; trusted only by GitHub Actions on the `main` branch of this repository (OIDC); push images and the Helm chart to the project ECR repositories; pull images and read the DEV parameters for the DEV deploy; send SSM Run Command (`AWS-RunShellScript` only) to the Owner-tagged server for the PROD deploy; no access to the PROD parameters |
| IAM role (scheduler)  | `trainee-30243-garighor-role-scheduler`                                                                                         | Same boundary; trusted only by EventBridge Scheduler in this account; start and stop the one EC2 instance only                                                                                                                                                                                                                                              |
| ECR repositories      | `trainee-30243-garighor-ecr-<service>`, `trainee-30243-garighor-ecr-chart/garighor`                                             | One per image, plus one for the Helm chart as an OCI artifact; immutable tags; scan on push                                                                                                                                                                                                                                                                 |
| S3 buckets            | `-s3-iac-state`, `-s3-backup`, `-s3-data-raw`                                                                                   | Private, encrypted, public access blocked                                                                                                                                                                                                                                                                                                                   |
| Parameter Store       | PROD: `/trainee-30243/garighor/<name>`; DEV: `/trainee-30243/garighor/dev/<name>`                                               | Ten parameters per environment, created by Terraform in `storage/`: nine independently generated SecureString values written through `value_wo`, and one String for the owner username. Secret values never reach the Terraform state. The Databricks token is added with the export job                                                                    |
| CloudWatch            | Log groups `/trainee-30243/garighor/<part>`; EC2 status-check alarm                                                             | Logs kept 7 days; the twelve log groups (one per part, including Prometheus, Alertmanager and Grafana) are created by Terraform in `storage/`, so a rebuild of `platform/` keeps them                                                                                                                                                                       |
| SNS topic             | `trainee-30243-garighor-sns-alerts`                                                                                             | Email subscription for alerts                                                                                                                                                                                                                                                                                                                               |
| EventBridge Scheduler | Group `trainee-30243-garighor-schedulegroup-server` with `-schedule-start`, `-schedule-stop` and `-schedule-holiday-<yyyymmdd>` | Group created by Terraform in `storage/`, so a rebuild of `platform/` never deletes it; schedules created in `platform/`; start 09:00, stop 19:00, Monday to Friday Asia/Dhaka; one-time stop at 09:15 on weekday holidays (16 and 25 December)                                                                                                             |

## 8. Kubernetes and deployment

- One Helm chart, `infra/helm/garighor`, deploys all parts and data stores as one release; DEV and PROD differ only in their values files.
- Every pod has CPU and memory requests and limits. Every app and data store pod also has a readiness probe and a liveness probe and runs as a non-root user; the one exception is the Fluent Bit log collector (section 10).
- Stateless services run two replicas in PROD so a single pod failure does not stop the gate.
- A release restarts only the parts whose image changed. The deploy scripts look up the digest of every image in ECR and Helm deploys each part by digest; pod labels carry no image tag or chart version. Stateless parts roll one new pod at a time (`maxSurge: 1`, `maxUnavailable: 0`), so an old pod stops only after its replacement is Ready. Startup probes allow up to 5 minutes and wait 5 seconds for each answer, and liveness probes restart a container only after one minute without an answer, because the t3a.medium can run out of CPU credits during a release; on 15 December a PROD promote that restarted every pod was rolled back for this reason. A Restore PROD recovery deploys by commit tag, so the first normal deploy after it restarts every pod once.
- Traefik, bundled with k3s, is the ingress: `/` goes to the web app and `/api/*` to the services.
- Secrets are read from Parameter Store at deploy time by `scripts/create-secrets.sh` and created as eight Kubernetes Secrets. The script takes the parameter path as an argument and uses `/trainee-30243/garighor` (PROD) when none is given; DEV passes `/trainee-30243/garighor/dev`. Secrets are encrypted at rest by k3s secrets encryption, with an encrypted disk in PROD. Only the pod that needs a Secret receives it; app service accounts cannot read Secrets, and the PROD Kubernetes API is reachable only from the server through SSM. Secrets are never stored in the repository or in images.
- The chart is packaged and stored in ECR as an OCI artifact (`trainee-30243-garighor-ecr-chart/garighor`). Its tags are immutable, so every chart change gets a new chart version in `Chart.yaml`.
- PROD deploys run `helm upgrade --install --rollback-on-failure` on the server through SSM Run Command, so a release that does not become healthy is rolled back automatically. `--rollback-on-failure` is the Helm 4 name of `--atomic`. `helm rollback` returns to a previous release on demand. Helm waits up to 15 minutes for the release and up to 15 minutes more for an automatic rollback, so the SSM command may run for 60 minutes and the workflow for 75 minutes; a command stopped during a rollback leaves the release locked (`pending-rollback`) until `helm rollback` is run on the server.
- `scripts/deploy-prod.sh` looks up the digest of every image for the commit tag in ECR (and stops if one is missing), pushes the chart version if it is new, and sends `scripts/create-secrets.sh`, `scripts/server-deploy.sh` and the list of digests to the server in one Run Command. On the server, `server-deploy.sh` installs the aws CLI and the pinned Helm version if they are missing, creates the Secrets, refreshes the ECR pull Secret with the server role, downloads the chart and runs the upgrade. Each deploy and its output stay in the SSM Run Command history.
- NetworkPolicies allow only the connections shown in section 4. `deny-all-ingress` makes every pod in the namespace refuse incoming connections, and each rule under `networkPolicy.rules` in `values.yaml` opens one part on one port for the listed parts only; Traefik in `kube-system` reaches the five parts the browser uses. k3s enforces them with its built-in network policy controller, and a refused connection fails at once (for example, spaces-api to redis gets `ECONNREFUSED`).

## 9. Release pipeline

| Stage              | What happens                                                                                                                                                                                                                                              | Fails the run when                                     |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| Unit tests         | Tests for every part on every run, with Postgres and Redis started as job services so the database tests also run                                                                                                                                         | Any test fails                                         |
| Lint               | ESLint for the web app; `ruff check` and `ruff format --check` for the Python services; the web app is also built                                                                                                                                         | Any rule is broken                                     |
| Code scan (SAST)   | Semgrep 1.189.0 with the default ruleset (`p/default`) over the repository; accepted exceptions are listed in ADR 0011                                                                                                                                    | Any finding                                            |
| Secret scan        | gitleaks over every commit in the history of the checked-out commit (other branches are not scanned); known test values are listed in `.gitleaksignore`                                                                                                   | A secret is found                                      |
| Dependency scan    | `trivy fs` over the npm and Python dependency files                                                                                                                                                                                                       | A fixable HIGH or CRITICAL finding                     |
| Configuration scan | `trivy config` over Dockerfiles, Terraform and the Helm chart rendered with the PROD values                                                                                                                                                               | A HIGH or CRITICAL misconfiguration                    |
| Build              | Container image per changed part, tagged with the commit SHA, only on `main` after all gates pass; an unchanged part keeps its image, which gets the new commit tag in ECR without a rebuild (same digest), so all nine images of a release share one tag | The build fails                                        |
| Image scan         | `trivy image` on each image                                                                                                                                                                                                                               | A fixable HIGH or CRITICAL finding                     |
| SBOM               | `trivy image --format cyclonedx`, stored with the pipeline run                                                                                                                                                                                            | —                                                      |
| Push               | Images pushed to ECR                                                                                                                                                                                                                                      | —                                                      |
| Deploy DEV         | The runner in the DEV VM loads the DEV secrets, looks up the image digest of every part for the commit tag, runs `helm upgrade --rollback-on-failure` with those digests, prints the running digests and runs the end-to-end check                        | Pods do not become Ready or the end-to-end check fails |
| Approve            | The engineer starts the Promote to PROD workflow with the approval box ticked; it picks the newest `main` commit whose CI run, including DEV, succeeded                                                                                                   | Box not ticked, or the commit has not passed DEV       |
| Deploy PROD        | The same commit tag, so the same digests, deployed by digest with `helm upgrade --rollback-on-failure` through SSM Run Command; the running image digests are printed for comparison with DEV                                                             | Pods do not become Ready (automatic rollback)          |

The stages from unit tests to configuration scan are the gates. They run in parallel in `.github/workflows/ci.yml` on every pull request to `main` and on every push to `main`. The job "All checks passed" fails when any gate fails, and the `main` ruleset requires this job before a pull request can be merged. On `main`, the image jobs start only after this job passes, so an image is never built from code that failed a gate. Pull requests do not sign in to AWS, because the CI role trusts only `main`.

The pipeline runs on GitHub Actions, with OIDC access to AWS through the role `trainee-30243-garighor-role-ci`, and a self-hosted runner in the DEV VM for the DEV deploy. If GitHub Actions cannot be used, Jenkins on the DEV VM runs the same stages as a fallback. See [ADR 0008](adr/0008-ci-cd-tool.md).

After the image jobs, the job "Deploy to DEV" runs on the self-hosted runner in the DEV VM (label `garighor-dev`), because GitHub-hosted runners cannot reach the VM. The runner is installed with `infra/vagrant/install-runner.sh`, stores no AWS keys and gets the CI role for each job through OIDC. It runs `scripts/deploy-dev.sh` and `scripts/e2e-dev.sh`. If the VM is off, the job waits and that commit cannot be promoted.

The PROD deploy is the workflow Promote to PROD (`.github/workflows/deploy-prod.yml`). It is started by hand; ticking the approval box is the approval, and the run summary records the release, the CI run that passed DEV and who approved it. With no image tag it takes the newest `main` commit whose CI run succeeded, so only a release that passed DEV can reach PROD. It runs `scripts/deploy-prod.sh` with the CI role. Trainee IAM users may not send SSM Run Commands, so PROD is deployed only through this pipeline. GitHub environment reviewers are not available for private repositories on this plan, and an environment would change the OIDC subject that the CI role trusts (ADR 0008).

## 10. Observability

| Need                 | How                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Health of every part | Prometheus 3.17.0 in the GariGhor chart (DEV and PROD) finds the app pods through the Kubernetes API (a Role that may only read pods in the namespace) and scrapes `/metrics` of every pod of the five services every 30 seconds, plus itself, Alertmanager and Grafana; metrics are kept 7 days (at most 1.5 GB) on a volume. Grafana 13.4.0 (our hardened image, ADR 0016) has Prometheus as its data source; dashboards are stored as code                                                                |
| Alerts               | Rules in `infra/helm/garighor/files/prometheus-rules.yaml` (first rule: a target down for 2 minutes). On PROD, Alertmanager 0.35.1 sends to the SNS topic with the server role (`sns:Publish` on that topic only), which emails the engineer; it uses host networking to reach the role, and its port 9093 is closed in the security group. On DEV alerts stay in Alertmanager. A pod kill must trigger an alert                                                                                             |
| Server down          | CloudWatch alarm on the EC2 status check, sent to the same SNS topic                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Logs                 | Container logs sent to CloudWatch Logs, kept 7 days. On PROD, one Fluent Bit pod (AWS for Fluent Bit 3.5.12, pinned by digest) reads the container log files and sends each part to `/trainee-30243/garighor/<part>`, one log stream per pod. It runs as root with a read-only file system, no Linux capabilities and host networking, because the files are root-only and the server role is reachable only from the host network (ADR 0006). DEV has no AWS role, so DEV logs are read with `kubectl logs` |
| Service level (SLO)  | 99.5% of check-ins and check-outs succeed in under 1 second during working hours, measured from request metrics                                                                                                                                                                                                                                                                                                                                                                                              |
| Access to Grafana    | Not exposed publicly. PROD: SSM Session Manager port forwarding to port 30300 on the server (closed in the security group); DEV: `kubectl port-forward`. Admin password generated in Parameter Store (`grafana-admin-password`). Its liveness check uses `/healthz` (web server only, as in the official Grafana Helm chart) with a 30-second timeout, so a slow database check does not restart it; readiness uses `/api/health`                                                                            |

## 11. Backup and recovery

| Item                 | Design                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Backups              | `pg_dump` of all four databases to the backup bucket every hour on the hour (Asia/Dhaka) while the server is running. On PROD, the `backup` CronJob in the Helm chart saves each database with our Postgres image and copies the files with the official AWS CLI image (pinned by digest) to `trainee-30243-garighor-s3-backup/postgres/<date>/<time>/` (UTC). It uses host networking to reach the server role, runs as a non-root user, never runs twice at the same time, and skips a run missed while the server was stopped. DEV has no AWS role, so DEV has no backups |
| Recovery point (RPO) | Target within 1 hour                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Recovery time (RTO)  | Target under 30 minutes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Restore drill        | Restore all four databases into a fresh PROD environment and compare row counts and known parking visits and invoices against the source                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Failure tests        | Kill a service pod, stop Postgres, reboot the server; each result recorded in the Recovery Plan and Test Report                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| Full rebuild         | Terraform recreates the platform; k3s installs from user data; the Restore PROD workflow deploys the application and restores the selected S3 backup                                                                                                                                                                                                                                                                                                                                                                                                                         |

### 11.1. Full recovery procedure

Promote to PROD remains the normal deployment workflow. Restore PROD is a separate manually triggered workflow that prepares the fresh server and restores the four databases in one run. Both workflows share the same concurrency group.

Before a controlled rebuild:

- Suspend the scheduled backup CronJob and wait for any active backup to finish.
- Stop all six application deployments and wait for their pods to terminate.
- Create a final backup Job.
- Validate all four backup files and record the backup folder, timestamp, database row counts and known parking records.
- Record the EC2 instance ID, root volume ID and PVC identities.

Destroy and apply only the Terraform `platform/` layer. The `storage/` layer remains unchanged, preserving S3 backups, ECR images and charts, Parameter Store secrets and CloudWatch log groups.

Verify that the new EC2 instance is registered with Systems Manager, cloud-init has completed, the k3s node is Ready, and no GariGhor namespace or existing application PVCs are present.

Run Restore PROD on `main` with the full image commit SHA, the selected backup folder and the confirmation `RESTORE-PROD`.

The workflow:

1. Prepares the fresh server using the existing deployment scripts.
2. Creates Secrets from Parameter Store and deploys PostgreSQL, Redis and Mailpit.
3. Keeps all application deployments at zero replicas and disables the backup CronJob and monitoring.
4. Checks that the PostgreSQL databases contain no application tables and Redis is empty.
5. Downloads and validates all four backup archives.
6. Restores each database using `pg_restore --exit-on-error --single-transaction`.
7. Reports restored row counts and database restore duration.
8. Starts one replica of each application sequentially, waiting for each deployment to become Ready.
9. Increases each application to two replicas sequentially, waiting for each deployment to become Ready.
10. Verifies that all six application deployments and all three StatefulSets are Ready.
11. Applies the normal PROD Helm values with `--rollback-on-failure --wait` to reconcile the release and enable hourly backups and monitoring.
12. Removes the recovery marker after successful completion.

The application startup order is users-api, spaces-api, billing-api, sessions-api, notifier-worker and web. Each rollout has a 120-second timeout.

Sequential startup reduces simultaneous CPU demand on the t3a.medium instance. Standard CPU credit mode is retained without changing the instance type or introducing additional infrastructure.

After recovery:

- Verify the new EC2 instance, root volume and PVC identities.
- Compare restored row counts and known parking records against the pre-rebuild evidence.
- Verify Helm reconciliation, application readiness and automatic recovery marker removal.
- Run the full PROD end-to-end test, including receipt email delivery.
- Verify that the hourly backup CronJob is enabled and successfully uploads all four database dumps to S3.

### 11.2. Failed recovery

If Restore PROD fails at any step, inspect the workflow output and SSM command result.

If application startup fails, the recovery script attempts to stop all application deployments and remove the backup CronJob. The recovery marker remains in place.

Confirm that the previous SSM command has stopped, then destroy and apply only `platform/` again and rerun Restore PROD on the fresh server.

Do not remove the recovery marker manually, run a normal deployment or restore into partially recovered databases. The marker is removed only after successful automated recovery.

If the newly rebuilt instance cannot register with Systems Manager, inspect EC2 health, boot logs, instance profile association and IAM permissions before deciding on corrective action. Repeated platform rebuilds without investigation are not recommended.

The restore SSM command has a 45-minute execution timeout. The GitHub Actions job has a 90-minute timeout. These are execution limits, not recovery time targets.

### 11.3. Recovery limitations

- Restoration is allowed only on a fresh empty server, not on a running application database.
- Redis starts empty after a rebuild. Receipt events still pending at failure time may be lost. The application uses Redis database 0; no Redis backup or flush is performed.
- Historical Mailpit messages are not recovered.
- The engineer explicitly selects a complete backup taken before the rebuild.
- The engineer supplies the application image commit SHA.
- Restored row counts are compared manually against the pre-rebuild baseline.
- Fresh storage is verified using the new EC2 instance, root volume and PVC identities.
- Each database restore is transactional, but the four restores do not form a single transaction.
- The four databases are backed up separately. Application writes are stopped before the final backup in the controlled drill.
- An SSM polling timeout does not guarantee that the remote command has stopped.
- Failure cleanup is best-effort and may not complete if the remote process is forcibly terminated.
- Standard CPU credit mode limits sustained CPU performance when credits are exhausted. Sequential startup reduces peak demand but does not guarantee the RTO target.
- Application readiness is checked before enabling backups. Services may still become unhealthy during or after the final Helm upgrade.
- SSM registration may be delayed or fail during fresh platform initialization. The definitive cause of the registration failure observed during the second drill remains unconfirmed.
- Hourly backups do not run while the server is stopped.

### 11.4. Recovery verification

Record the selected backup timestamp, row counts before and after recovery, observed data loss, Terraform rebuild duration, Restore PROD workflow duration, database restore duration, sequential startup duration and full end-to-end test result.

Measure RTO from service interruption until the application is functional again. Measure RPO using the recovered data point and the interruption time.

The recovery drills performed under W3 Task #662419 verify the automated database recovery implementation and provide preliminary recovery measurements for the formal recovery drill planned in Week 4 under Task #659226.

#### First recovery drill — 14 December 2026

The Restore PROD workflow introduced in PR #33 restored all four PostgreSQL databases in 19 seconds, including row-count verification. All 53 checked rows matched the source counts, and the known parking visit and invoice were recovered.

The automated workflow failed during simultaneous application startup. Investigation showed a CPU credit balance close to zero, a load average of 41.58 and CPU steal time of 78%. Several application containers restarted after failing their health probes.

Available memory and disk space were sufficient during the investigation. The evidence indicated severe CPU throttling as the primary application startup bottleneck.

Helm rolled back successfully. All application deployments returned to zero replicas, the backup CronJob was removed, and the recovery marker remained in place.

Manual sequential startup restored application availability. Each service was started with one replica and then increased to two replicas after readiness verification. Helm was reconciled with the normal PROD configuration, and hourly backups were reactivated.

The PROD end-to-end test passed all 10 checks, including receipt email delivery.

Functional recovery was confirmed after 1 hour 4 minutes 48 seconds, exceeding the 30-minute RTO target.

The manual intervention demonstrated a possible solution but did not establish successful automated recovery.

PR #34 incorporated the following corrections into the automated recovery workflow:

- Sequential application startup from zero to one replica.
- Sequential scaling from one to two replicas.
- Readiness checks after each rollout.
- Final readiness verification before Helm reconciliation and backup activation.
- Best-effort failure cleanup.
- Revised SSM execution and polling timeouts.

The EC2 instance type, standard CPU credit mode and existing infrastructure configuration were retained.

Bash syntax and Git whitespace validation passed. Gitleaks reported no secret leaks. Trivy reported no findings, but its scan coverage was not confirmed.

#### Second recovery drill — 14 December 2026

A new final backup was created after stopping application writes. All four backup archives were validated before destroying the platform.

The database baseline contained 55 checked rows, including the additional parking visit and invoice created during the first drill's successful end-to-end test.

The first rebuilt EC2 instance passed its health checks, completed cloud-init and installed k3s successfully. However, the SSM agent failed to acquire IAM credentials and could not register with Systems Manager.

The investigation verified:

- EC2 system and instance health checks.
- Cloud-init completion and k3s installation.
- SSM agent startup and credential acquisition errors in the EC2 boot logs.
- Correct IAM instance profile association.
- Correct IAM role membership within the instance profile.
- Presence of the core SSM permissions in the Terraform-managed inline IAM policy.

IAM credential propagation delay was suspected, but the definitive root cause was not established.

An additional Terraform platform rebuild restored SSM connectivity. No IAM permissions, instance type or CPU credit settings were changed.

The original service interruption timestamp was retained so that the additional rebuild and troubleshooting time remained included in the preliminary recovery measurement.

The corrected Restore PROD workflow then completed successfully without manual application startup or scaling.

All six application deployments reached two ready replicas, all three StatefulSets were ready, and Fluent Bit was running. All 16 pods had zero restarts at the verification point.

| Verification                                  | Result                       |
| --------------------------------------------- | ---------------------------- |
| Recovery backup folder (UTC)                  | `postgres/2026-12-14/1057`   |
| Backup archives validated                     | 4/4                          |
| Databases restored                            | 4/4                          |
| Checked rows before recovery                  | 55                           |
| Checked rows after recovery                   | 55                           |
| Observed row-count loss                       | Zero                         |
| Known parking visits and invoices             | Both records matched exactly |
| Fresh EC2, EBS and PVC identities             | Verified                     |
| EBS encryption                                | Enabled                      |
| Recovery environment preparation              | 2 minutes 27 seconds         |
| Database restore and application startup step | 11 minutes 8 seconds         |
| Total Restore PROD workflow                   | 13 minutes 43 seconds        |
| Application replicas                          | 12/12 Ready                  |
| Total pods                                    | 16/16 Ready                  |
| Container restarts at verification            | Zero                         |
| Manual application recovery intervention      | None                         |
| Helm reconciliation                           | Successful                   |
| Recovery marker removal                       | Automatic                    |
| Hourly backup activation                      | Automatic                    |
| PROD end-to-end test                          | 10/10 passed                 |
| First scheduled backup after recovery         | Completed in 23 seconds      |
| Post-recovery S3 uploads                      | 4/4 successful               |
| Post-recovery backup folder (UTC)             | `postgres/2026-12-14/1200`   |

The end-to-end test verified owner authentication, unauthorized request rejection, parking space availability, vehicle check-in, duplicate check-in prevention, parking space allocation, vehicle check-out, parking space release, invoice verification and receipt email delivery.

Mailpit was accessed privately through Kubernetes port forwarding and an SSM tunnel without exposing the service publicly.

The successful workflow, independent database checks, end-to-end test and post-recovery backup demonstrate that the corrected automated recovery implementation works on a fresh PROD environment.

#### Preliminary recovery time and data loss

All operational times below are in Asia/Dhaka.

| Measurement                        | First drill      | Second drill     |
| ---------------------------------- | ---------------- | ---------------- |
| Service interruption started       | 2:59:18 PM       | 4:55:15 PM       |
| Functional recovery confirmed      | 4:04:06 PM       | 6:07:20 PM       |
| Time until functional verification | 1h 04m 48s       | 1h 12m 05s       |
| RTO target                         | Under 30 minutes | Under 30 minutes |
| Preliminary RTO result             | Not achieved     | Not achieved     |
| RPO target                         | Within 1 hour    | Within 1 hour    |
| Checked rows recovered             | 53/53            | 55/55            |
| Observed row-count loss            | Zero             | Zero             |
| Automated recovery                 | Failed           | Passed           |
| Manual application intervention    | Required         | Not required     |

The first drill exceeded the RTO target because of application startup failures, CPU throttling, troubleshooting and manual corrective recovery.

The corrected workflow in the second drill completed in under 14 minutes, but the overall preliminary RTO target was still missed. The additional platform rebuild following the SSM connectivity failure contributed to the delay. Manual evidence collection and functional verification also extended the measured verification time.

The exact moment when the application became fully functional was not independently measured. The recorded duration therefore represents the time until confirmed functional recovery, rather than an independently measured duration of application unavailability.

The automated workflow execution duration must not be reported as the overall RTO.

Both controlled drills stopped application writes before creating the final backup. No missing rows or changes to the selected business records were observed.

The preliminary data recovery checks showed no observed row loss in either controlled drill. These results demonstrate recovery from the selected backups but do not establish zero data loss for every possible unplanned failure.

Formal time-based RPO measurement against the one-hour target remains planned for W4 Task #659226.

#### Lessons learned and future improvements

- Sequential application startup reduces simultaneous CPU demand on the existing t3a.medium instance.
- Standard CPU credit mode is retained to comply with project constraints.
- Successful database restoration alone does not establish full application recovery.
- Application readiness and end-to-end functionality must both be verified.
- SSM registration should be verified before starting recovery.
- Investigate IAM credential availability during fresh platform initialization to improve rebuild reliability.
- Improve automatic discovery of the latest complete backup and suitable application image tag, while retaining manual overrides for controlled recovery.
- Automate post-recovery functional verification to reduce measurement delays.
- Repeat recovery-time measurement during the formal W4 drill to evaluate the RTO and RPO targets.

#### W3 completion and W4 follow-up

W3 Task #662419 demonstrated successful automated database recovery after a fresh PROD rebuild. The corrected recovery pipeline restored all four databases, preserved the checked business records, started the application services automatically and reactivated scheduled backups.

The preliminary RTO target was not achieved. Overall recovery-time optimization and the unresolved SSM initialization issue remain improvement areas.

Formal RTO and RPO verification will continue under W4 Task #659226, with detailed recovery procedures, measured results, failure tests and supporting evidence recorded in the Recovery Plan and Test Report.

## 12. Security

| Area                   | Control                                                                                                                                                                                                                                                                                                                                                              |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Secrets                | Separate DEV and PROD Parameter Store paths with independently generated SecureString values (AWS-managed key `aws/ssm`), written by Terraform without storing them in its state; each environment rotates on its own through `secrets_version` (PROD) and `dev_secrets_version` (DEV); gitleaks in the pipeline; `.env` files are not committed                     |
| Parameter access       | The PROD server role may read only the ten PROD parameter ARNs (`ssm:GetParameter`); it has no path-wide or by-path access, so a DEV parameter returns AccessDenied. The trainee IAM user keeps access to both paths for administration. The Databricks token will require explicit access permissions when the export job is implemented                            |
| Secrets in the cluster | k3s secrets encryption at rest (`--secrets-encryption`, checked with `k3s secrets-encrypt status`); each pod mounts only its own Secret; app service accounts have no RBAC permission to read Secrets; `automountServiceAccountToken: false`                                                                                                                         |
| Kubernetes API         | Port 6443 not open in the security group; `kubectl` only on the server through SSM; kubeconfig readable by root only (`0600`)                                                                                                                                                                                                                                        |
| Server                 | EBS volume encrypted (AWS-managed key `aws/ebs`); IMDSv2 required with hop limit 1, so ordinary pods cannot use the server's IAM role; only the backup, export and log-forwarding pods, which need AWS, reach it through host networking                                                                                                                             |
| Access to AWS          | Personal IAM user with MFA; roles carry the trainee permissions boundary and only the permissions they need                                                                                                                                                                                                                                                          |
| Server access          | No SSH and no port 22; administration through SSM Session Manager                                                                                                                                                                                                                                                                                                    |
| Network                | Inbound 80 and 443 only; NetworkPolicies inside the cluster refuse every connection that section 4 does not need; databases and Redis not exposed                                                                                                                                                                                                                    |
| Supply chain           | Semgrep code scan, Trivy dependency, configuration and image scans, an SBOM per image, ECR scan on push; our images run as non-root users, and the Fluent Bit and AWS CLI images from AWS are pinned by digest and scanned with Trivy before use; GitHub Actions pinned to full commit SHAs and the Trivy and Helm downloads checked against their SHA-256 checksums |
| Identifiers in code    | The AWS account ID, role ARN and ECR address in the workflow, and the GitHub owner and repository IDs in the CI role trust policy, are identifiers, not credentials; the CI role accepts only GitHub tokens for this repository's `main` branch, and no AWS access keys are stored anywhere                                                                          |
| Application            | Signed tokens with roles; owner-only actions refused for caretakers                                                                                                                                                                                                                                                                                                  |
| Personal data          | Driver emails are used only for receipts; plates are hashed and emails dropped before the report                                                                                                                                                                                                                                                                     |

## 13. Daily data pipeline

| Step     | What happens                                                                                                                                                      | Where                   |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- |
| Extract  | Export CronJob at 18:00 reads records changed since the last run (by `updated_at`) with read-only logins, using its own role `trainee-30243-garighor-role-export` | PROD cluster            |
| Keep raw | Files written unchanged to `trainee-30243-garighor-s3-data-raw/<entity>/date=YYYY-MM-DD/`, never edited or deleted                                                | S3                      |
| Send     | The same files uploaded to a Unity Catalog volume through the Databricks Files API                                                                                | Databricks Free Edition |
| Clean    | Bronze to silver: types fixed, duplicates removed, plate hashed, email dropped; MERGE on business keys                                                            | Databricks job          |
| Check    | Not empty, no duplicates, required fields present, sensible values, totals match the source                                                                       | Databricks job          |
| Report   | Gold tables with the RP-01 to RP-05 figures; AI/BI dashboard                                                                                                      | Databricks              |
| Alert    | Job failure email with the day, the step and the reason                                                                                                           | Databricks              |

The job takes the date as a parameter, so any day can be re-run or back-filled without duplicates, and silver and gold can be rebuilt from raw. Jobs, tables and the dashboard are defined in the repository as a Databricks Asset Bundle. The Databricks token is stored in Parameter Store at `/trainee-30243/garighor/databricks-token`.

## 14. Cost controls

- EventBridge Scheduler stops the server at 19:00 and starts it at 09:00 on working days; the platform comes back healthy without manual steps.
- The Friday 19:00 stop keeps the server off over the weekend. On weekday holidays the 09:00 start still runs, so a one-time schedule stops the server again at 09:15. Each weekend and holiday stop is recorded in Redmine.
- Logs are kept for 7 days; no NAT gateway, load balancer or Elastic IP.
- Cost Explorer is checked twice a week; the Cost Report gives the current and monthly cost.
- All resources are destroyed at handover.

## 15. Open items

| Item                                                        | Status                                                                                                                                                                                                                 |
| ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CI role `trainee-30243-garighor-role-ci` for GitHub Actions | Closed: approved by the client on 8 December and created in Terraform (#659151)                                                                                                                                        |
| Memory requests and limits per pod                          | Closed: measured on PROD on 15 December before monitoring was added (#659214): 3844 MiB in total, 1950 MiB available, 16 pods using 480 MiB, 1612 MiB (41%) requested; monitoring adds 480 MiB of requests (about 54%) |
| Log forwarder for CloudWatch Logs                           | Closed: Fluent Bit in the Helm chart, chosen in WBS 2.4.4 (#659160, ADR 0006)                                                                                                                                          |
