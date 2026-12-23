# Project Plan

| Item    | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Project | GariGhor                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| Version | 1.6                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Date    | 23 December 2026                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Author  | Adnan Sarkar (trainee-30243)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| Redmine | #659097, #660635, #661554, #662416, #662417, #662419, #664294, #663919, #659235                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Changes | **1.1:** dates updated for the final freeze on 24 Dec; specification renamed<br>**1.2:** W2 hours and must-have rows updated for Tasks #661223 and #661554<br>**1.3:** Checkpoint 2 review corrections added to W3, with updated estimates and must-have coverage<br>**1.4:** W3 and W4 hours and must-have rows updated for the Tasks added after Checkpoint 3; decision records 0012 to 0017 added to the tool choices; monitoring row added and the DEV row corrected; CPU credit risk and the measured cost added<br>**1.5:** the public IP risk updated: PROD now uses HTTPS (ADR 0018)<br>**1.6:** Updated to match the finished platform |
| Status  | For client review                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |

## Contents

| Section                                                    | What it covers                                     |
| ---------------------------------------------------------- | -------------------------------------------------- |
| [1. Purpose](#1-purpose)                                   | What this plan is for                              |
| [2. Scope and deliverables](#2-scope-and-deliverables)     | What the client receives and when                  |
| [3. Architecture](#3-architecture)                         | What is built                                      |
| [4. Proving each must-have](#4-proving-each-must-have)     | How every handbook must-have is shown working      |
| [5. Tool choices](#5-tool-choices)                         | Tools, alternatives considered and the reason      |
| [6. Milestones and work plan](#6-milestones-and-work-plan) | Weekly phases, checkpoints and Redmine structure   |
| [7. Engineering standards](#7-engineering-standards)       | Repository, branches, commits, naming and versions |
| [8. Daily working rhythm](#8-daily-working-rhythm)         | How each working day runs                          |
| [9. Risks](#9-risks)                                       | What could stop the work and the response          |
| [10. Cost](#10-cost)                                       | Expected cost and how it is kept low               |
| [11. Related documents](#11-related-documents)             | Where the details live                             |

## 1. Purpose

This plan defines how GariGhor moves from a locally running application to a production platform on AWS between 1 and 29 December 2026. It sets out the deliverables, the acceptance evidence for each requirement, the selected tools, the schedule, the risks, the expected cost and the engineering standards.

## 2. Scope and deliverables

The business scope is defined in the [BRD](01-brd.md). The work breakdown is in the [WBS](02-wbs.md).

| Checkpoint | Date                | Deliverables                                                                                                                                                                                                                                              |
| ---------- | ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Kickoff    | Tue 1 Dec           | Application chosen, private repository with application code only, Redmine project ready                                                                                                                                                                  |
| 1          | Fri 4 Dec           | Application running locally; BRD, WBS, Project Plan, Technical Specification v1; Redmine plan; Databricks path tested once                                                                                                                                |
| 2          | Fri 11 Dec          | DEV and PROD built from code; every part in containers on Kubernetes; everything tagged and named by the rules                                                                                                                                            |
| 3          | Fri 18 Dec          | A change reaches PROD tested, security-checked, as the same build, with approval; rollback without downtime; health, alerts and a measured service level; Checkpoint 2 review corrections completed                                                       |
| 4          | Thu 24 Dec          | Backups and a proven restore; failures rehearsed; security review; daily report working; cost known; Operations Runbook, Recovery Plan and Test Report, Cost Report, final Technical Specification, all decision records; Checkpoint 3 review corrections |
| Freeze     | Thu 24 Dec, 17:00   | Final release tagged; release declaration and slides (at most 8) submitted on Redmine; no changes after this                                                                                                                                              |
| Handover   | Mon 28 Dec, 8:50 AM | Platform restarted before the slot; final presentation; live destroy of AWS resources; proof that nothing billable is left and reflection on the same day; tickets and time logs closed                                                                   |

Out of scope: new application features. Application code is frozen after Checkpoint 1, apart from fixes.

## 3. Architecture

![GariGhor architecture](architecture/garighor-architecture.png)

Source: [garighor-architecture.drawio](architecture/garighor-architecture.drawio). The release pipeline is GitHub Actions; Jenkins on the DEV VM is the fallback if GitHub Actions cannot be used (ADR 0008). The diagram shows what was built.

| Area          | Design                                                                                                                                                                       |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Application   | web (React), users-api and spaces-api (Node.js), sessions-api and billing-api (Python FastAPI), notifier worker (Python)                                                     |
| Data          | One Postgres instance with four databases, one per service; Redis for the `invoice.paid` stream; Mailpit as the test mail inbox                                              |
| DEV           | Vagrant VM on the engineer's laptop running k3s, deployed with the same Helm chart as PROD; backups and the export run only in PROD                                          |
| PROD          | One EC2 t3a.medium (30 GB gp3) in a public subnet running single-node k3s; only ports 80 and 443 open; no SSH                                                                |
| AWS services  | ECR, S3, IAM roles with the trainee boundary, Systems Manager (Run Command, Session Manager, Parameter Store), CloudWatch, SNS, EventBridge Scheduler, Lambda, Cost Explorer |
| Data pipeline | Export CronJob at 18:00 writes raw files to S3 and pushes them to Databricks Free Edition (bronze, silver, gold, dashboard)                                                  |
| Monitoring    | Prometheus, Grafana and Alertmanager in the cluster in both environments; CloudWatch alarms and an uptime check (Lambda) outside the server                                  |

The technical detail is in the [Technical Specification](04-technical-specification.md).

## 4. Proving each must-have

| #   | Must-have                         | How it is proven                                                                                                                                                                                                                              | Checkpoint | WBS                                                           |
| --- | --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- | ------------------------------------------------------------- |
| 1   | DEV and PROD environments         | The application works in the DEV VM and on the PROD address                                                                                                                                                                                   | 2          | 2.2.1, 2.2.2, 2.4.3, 2.6.2                                    |
| 2   | Infrastructure as code            | Both environments destroyed and rebuilt from code, with the time recorded                                                                                                                                                                     | 2          | 2.1.2, 2.1.3, 2.1.5, 2.2.1, 2.6.2, 4.5.4                      |
| 3   | Containers on Kubernetes          | `kubectl get pods` shows every part Ready in both environments                                                                                                                                                                                | 2          | 2.3.1, 2.3.3, 2.4.1, 3.1.4, 4.2.2                             |
| 4   | Safe, automated releases          | A commit reaches PROD after tests, lint, code, dependency, configuration, secret and image scans and approval; an SBOM is kept for each image; the DEV and PROD image digests match; a bad release is rolled back with no failed requests     | 3          | 2.3.2, 3.1.1 to 3.1.3, 4.8.2, 4.8.3, 4.9.1                    |
| 5   | Monitoring, alerts and SLO        | Dashboards for every part; killing a pod sends an alert email; the SLO panel shows the measured level                                                                                                                                         | 3          | 3.2.1, 3.2.2, 4.2.4, 4.7.3, 4.8.4, 4.9.2                      |
| 6   | Backups, recovery and chaos tests | Hourly backups in S3; a known parking record recovered after a PROD rebuild before Checkpoint 3; restore drill with measured RTO and RPO; pod, database and server failure tests                                                              | 4          | 2.5.1, 3.5.2, 4.1.1 to 4.1.4                                  |
| 7   | Security                          | Secret scan finds nothing; only 80 and 443 open; least-privilege roles; separate DEV and PROD secrets with restricted PROD parameter access before Checkpoint 3; NetworkPolicies; code, dependencies, configuration and images pass the scans | 4          | 2.1.1, 2.3.3, 2.4.2, 2.4.4, 3.1.1, 3.5.1, 4.2.1 to 4.2.4      |
| 8   | Daily data pipeline and report    | Several days of run history; a failed check and its email; the same day run twice with the same figures; silver and gold rebuilt from raw                                                                                                     | 4          | 1.2.4, 3.3.1 to 3.3.4, 4.3.1, 4.3.2                           |
| 9   | Cost known and low                | Server stops every evening and before weekends and holidays; Cost Explorer checked twice a week; Cost Report                                                                                                                                  | 4          | 2.4.5, 2.6.1, 3.4.1, 3.4.3, 4.4.1, 4.6.1, 4.8.1, 4.9.2, 5.1.2 |
| 10  | Handover documents                | PROD rebuilt using only the documents; gaps fixed; release declaration states what is in PROD                                                                                                                                                 | 4          | 1.1.10, 1.2.2, 1.2.3, 2.1.4, 4.5.1 to 4.5.3, 4.7.2            |

Evidence for each item is attached to its Redmine ticket and linked from the checkpoint evidence page.

## 5. Tool choices

Every important choice has a decision record in [docs/adr](adr/).

| Area                   | Choice                                                                                  | Also considered                                               | Reason                                                                                                                | ADR                                            |
| ---------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| Kubernetes             | k3s, single node, in DEV and PROD                                                       | EKS, kubeadm, Minikube                                        | Real Kubernetes that fits one 4 GB server; same distribution in both environments                                     | [0001](adr/0001-single-node-k3s.md)            |
| Infrastructure as code | Terraform with S3 state; Vagrant for the DEV VM                                         | CloudFormation, Pulumi                                        | One tool for all AWS resources; default tags set once for every resource                                              | [0002](adr/0002-terraform-for-aws.md)          |
| Packaging and deploy   | One Helm chart, `helm upgrade --rollback-on-failure` through SSM Run Command            | Argo CD, kubectl manifests                                    | No open port and no extra memory; automatic rollback on a failed release                                              | [0003](adr/0003-helm-through-ssm.md)           |
| Databases              | One Postgres in the cluster, one database per service                                   | Amazon RDS, one Postgres per service                          | RDS is not in the allowed services; one instance fits the memory budget                                               | [0004](adr/0004-postgres-in-cluster.md)        |
| Secrets                | SSM Parameter Store with separate DEV and PROD parameter paths                          | Sealed Secrets, Vault                                         | Named by the AWS guideline; no extra component; independent secret rotation and restricted PROD parameter access      | [0005](adr/0005-secrets-in-parameter-store.md) |
| Monitoring and logs    | Prometheus, Grafana, Alertmanager to SNS; CloudWatch Logs, alarms and an uptime check   | Loki, CloudWatch only                                         | Full service health in the cluster; CloudWatch catches the server itself going down                                   | [0006](adr/0006-monitoring-and-logs.md)        |
| Daily report           | Export CronJob to S3, pushed to Databricks Free Edition                                 | Airflow, a report inside Grafana                              | Required by the Data Engineering guideline; no extra scheduler                                                        | [0007](adr/0007-daily-report-pipeline.md)      |
| CI/CD                  | GitHub Actions, with OIDC access to AWS                                                 | Jenkins on the DEV VM (fallback)                              | No server to run, no stored AWS keys, free for this repository; Jenkins is used only if GitHub Actions cannot be used | [0008](adr/0008-ci-cd-tool.md)                 |
| Security scanning      | Semgrep (code), Trivy (dependencies, configuration, images, SBOM), gitleaks (secrets)   | CodeQL, Snyk, Checkov, Syft                                   | All free with no account; Trivy covers four checks with one tool; CodeQL is not free for private repositories         | [0011](adr/0011-security-scanning.md)          |
| Repository workflow    | Protected main, feature branches, squash merge                                          | Direct commits, merge commits                                 | Every change reviewed and traceable to one ticket                                                                     | [0009](adr/0009-repository-workflow.md)        |
| Cost control           | EventBridge Scheduler stops and starts the server                                       | Manual stop, Lambda function                                  | Required by the AWS guideline; no code to maintain                                                                    | [0010](adr/0010-server-schedule.md)            |
| Terraform layout       | Three layers by lifetime (bootstrap, storage, platform), each with its own state        | One folder and one state, Terraform workspaces                | A server rebuild never touches backups, raw data or images                                                            | [0012](adr/0012-terraform-layers.md)           |
| PROD network           | One public subnet, public IP given at each start, security group rules inside the group | Elastic IP, separate rule resources                           | Allowed by the AWS guideline and the trainee access rules                                                             | [0013](adr/0013-platform-network-security.md)  |
| Region                 | ap-south-1 (Mumbai)                                                                     | us-east-1                                                     | Lower server price and close to Dhaka; one region as the AWS guideline requires                                       | [0014](adr/0014-region-ap-south-1.md)          |
| Image registry         | Amazon ECR, one private repository per image, immutable tags, scan on push              | GitHub Container Registry, Docker Hub                         | Named in the AWS guideline; access through IAM roles, no stored password                                              | [0015](adr/0015-image-registry-ecr.md)         |
| Data store images      | A thin layer on each official Postgres, Redis, Mailpit and Grafana image                | Official images as they are, Docker Hardened Images           | Passes the image scan gate with the same trusted upstream image; no account needed                                    | [0016](adr/0016-hardened-data-store-images.md) |
| CPU credits            | Unlimited mode on the PROD server                                                       | Standard mode                                                 | Full speed when credits run out; approved by the instructor; any extra cost is shown by an alarm                      | [0017](adr/0017-cpu-credits-unlimited.md)      |
| HTTPS                  | Our own certificate on the public IP; HTTP only redirects                               | Let's Encrypt certificate for the IP, HTTP without a redirect | Encrypted with no domain or outside service; the browser warning is accepted                                          | [0018](adr/0018-https-own-certificate.md)      |

## 6. Milestones and work plan

Redmine holds the live plan: one Epic per week, Stories for results the client can see, and Tasks of 8 hours or less. The full breakdown, with dates and estimates, is in the [WBS](02-wbs.md).

| Week | Dates     | Epic                                                           | Milestone                                       |     Est. h |
| ---- | --------- | -------------------------------------------------------------- | ----------------------------------------------- | ---------: |
| W1   | 1–5 Dec   | Plan the engagement and run GariGhor locally (#659053)         | Checkpoint 1 · Plan approved                    |       30.0 |
| W2   | 7–11 Dec  | Put GariGhor live in DEV and PROD (#659132)                    | Checkpoint 2 · Platform live                    |      42.25 |
| W3   | 14–18 Dec | Ship changes safely and see every service's health (#659208)   | Checkpoint 3 · Safe changes, visible health     |       37.0 |
| W4   | 21–24 Dec | Prove GariGhor is ready and freeze the final release (#659224) | Checkpoint 4 and final freeze, Thu 24 Dec 17:00 |       42.5 |
| W5   | 28–29 Dec | Present and hand over GariGhor (#659240)                       | Final presentation, clean-up and reflection     |        4.5 |
|      |           |                                                                | **Total**                                       | **156.25** |

No work on 16 December (Victory Day), 25 December (Christmas) and 30 December; the server is stopped before both holidays. W1 includes the re-plan on 5 December (#660635) for the updated schedule.

W3 includes Story #662416 to address the Checkpoint 2 review findings on 14 December: separate DEV secrets (#662417) and restore the latest database backup after a PROD rebuild (#662419). Each Task is estimated at 2 hours. Both corrections are due before Checkpoint 3.

W4 includes Story #663913 for the Checkpoint 3 review corrections on 21 December, Story #664290 for the two follow-up points from the instructor (automatic rollback and the CPU credit alarm), Tasks for the items moved from Checkpoint 3 to W4, and Task #664507, which adds the service name to the PartDown alert. The full list is in the WBS.

## 7. Engineering standards

| Topic         | Standard                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Repository    | One private GitHub repository, `garighor`; the engineering lead is a collaborator                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Layout        | `services/<name>/` for each service, `web/` for the web app, `infra/` for infrastructure, `scripts/` for helper scripts, `docs/` for documents and decision records                                                                                                                                                                                                                                                                                                                                          |
| Branches      | `main` is protected: no direct push, no force push, no deletion, pull request required. Work happens on `feature/<ticket>-<short-name>`, created from the latest `main`. Branches are kept after merge as a record                                                                                                                                                                                                                                                                                           |
| Commits       | Message starts with a verb and ends with the ticket: `Add the BRD and WBS (refs #659096)`. Pushed history is never rewritten                                                                                                                                                                                                                                                                                                                                                                                 |
| Pull requests | One pull request per Task, squash-merged, with the same title as the commit                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| AWS naming    | `trainee-30243-garighor-<type>-<role>[-<nn>]`, lowercase, under 63 characters                                                                                                                                                                                                                                                                                                                                                                                                                                |
| AWS tags      | `Name`, `Owner=trainee-30243`, `Project=garighor`, `Environment=prod`, `CostCenter=bjit-academy-ysd6-devops-cloud-final-project`, set once as Terraform default tags                                                                                                                                                                                                                                                                                                                                         |
| Versions      | Container images are tagged with the commit SHA; the final release is tagged on `main` as `v1.0.0`                                                                                                                                                                                                                                                                                                                                                                                                           |
| Documents     | All documents as Markdown in one folder, `docs/`, numbered in reading order with the fixed names `01-brd.md`, `02-wbs.md`, `03-project-plan.md`, `04-technical-specification.md`, `06-runbook.md`, `07-recovery.md`, `08-cost-report.md`, `09-release-declaration.md`; decision records in `docs/adr/` as `0001-<decision>.md`; each document starts with its version and date; diagrams in `docs/architecture/`; `README.md` at the repository root holds the run steps; PDFs are exported only for Redmine |
| Evidence      | Files named `<ticket>-<what>-<result>.png`, attached to the ticket with a one-line description                                                                                                                                                                                                                                                                                                                                                                                                               |

## 8. Daily working rhythm

| When         | Action                                                                               |
| ------------ | ------------------------------------------------------------------------------------ |
| 09:00        | PROD server starts automatically. The day's one or two Tasks are set to In Progress  |
| During work  | Time is logged per activity on Tasks only, at the end of each phase, with real hours |
| Blocked      | A note starting `BLOCKED:` on the ticket the same day, with what was tried           |
| 18:00        | Daily export runs before the shutdown                                                |
| End of day   | Code pushed, tickets updated with evidence, time logged, daily progress note written |
| 19:00        | PROD server stops automatically                                                      |
| Twice a week | Cost Explorer checked and recorded                                                   |

## 9. Risks

| Risk                                                                                                               | Likelihood | Impact | Response                                                                                                        |
| ------------------------------------------------------------------------------------------------------------------ | ---------- | ------ | --------------------------------------------------------------------------------------------------------------- |
| 4 GB of memory is not enough for the app, data stores and monitoring                                               | Medium     | High   | Memory requests and limits on every pod; measured in Week 2; smaller retention for Prometheus                   |
| GitHub Actions cannot be used (CI role not approved or a blocking problem)                                         | Medium     | High   | Switch to the Jenkins fallback on the DEV VM; the pipeline stages stay the same (ADR 0008)                      |
| The public IP changes on every start (no Elastic IP allowed)                                                       | High       | Medium | Address found from the instance at start; HTTPS on the public IP with our own certificate (ADR 0018)            |
| Databricks Free Edition quota or availability limits                                                               | Low        | Medium | One run per day on the day's data only; full path tested in Week 1                                              |
| AWS refuses to create a needed resource because of the trainee access limits (permissions boundary or name prefix) | Medium     | Medium | Exact error sent to the trainer the same day; work continues on other Tasks meanwhile                           |
| Laptop or DEV VM failure                                                                                           | Low        | Medium | Everything in Git; the VM is rebuilt with one command                                                           |
| Cost higher than planned                                                                                           | Low        | Medium | Schedule stops the server; Cost Explorer twice a week; everything destroyed at handover                         |
| Time overrun on a Task                                                                                             | Medium     | Medium | Real hours logged; scope adjusted in Redmine and reported at the checkpoint                                     |
| The server runs out of CPU credits and slows down during a release or a restore                                    | High       | High   | Unlimited CPU credits (ADR 0017); an alarm emails when extra credits are charged                                |
| Final freeze on the same day as Checkpoint 4 leaves no buffer after 24 Dec                                         | High       | High   | Slides and release declaration drafted on 23 Dec; 24 Dec kept for the tag, submission and the CP4 evidence page |

## 10. Cost

| Item                          | Basis                                                  |
| ----------------------------- | ------------------------------------------------------ |
| EC2 t3a.medium                | Runs about 10 hours a day on working days only         |
| EBS gp3, 30 GB                | Billed all month, including when the server is stopped |
| S3, ECR, CloudWatch, SNS, SSM | Small volumes: backups, images, logs kept 7 days       |
| Databricks Free Edition       | No charge                                              |
| CI/CD                         | No charge (see ADR 0008)                               |

Estimated total: about 12 to 15 USD per month. Measured from Cost Explorer: 3.58 USD in December, read on 23 December, and about 4.9 USD expected up to the handover (Cost Report, `docs/08-cost-report.md`, WBS 4.4.1). Nothing is paid outside the assigned AWS account.

## 11. Related documents

| Document                       | Location                                                            |
| ------------------------------ | ------------------------------------------------------------------- |
| Business Requirements (BRD)    | [docs/01-brd.md](01-brd.md)                                         |
| Work Breakdown Structure (WBS) | [docs/02-wbs.md](02-wbs.md)                                         |
| Technical Specification        | [docs/04-technical-specification.md](04-technical-specification.md) |
| Decision records               | [docs/adr/](adr/)                                                   |
| Operations Runbook             | [docs/06-runbook.md](06-runbook.md)                                 |
| Recovery Plan and Test Report  | [docs/07-recovery.md](07-recovery.md)                               |
| Cost Report                    | [docs/08-cost-report.md](08-cost-report.md)                         |
| Release Declaration            | `docs/09-release-declaration.md`, added with the final release tag  |
| Architecture diagram           | [docs/architecture/](architecture/)                                 |
| Run the application locally    | [README.md](../README.md) (repository root)                         |
