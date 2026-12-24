# GariGhor

GariGhor (গাড়িঘর) is a parking management system for a single parking site. It replaces paper slips and cash records with digital check-in and check-out, automatic fees, email receipts and a daily report.

The application is six small services. This repository also holds everything needed to run them: the AWS infrastructure, the Kubernetes setup, the release pipeline, monitoring, backups and the daily data job. It is my final project for the YSD6 DevOps program at BJIT Academy.

## Contents

- [Results](#results)
- [The application](#the-application)
- [The infrastructure](#the-infrastructure)
- [Release pipeline](#release-pipeline)
- [Security](#security)
- [Monitoring and alerts](#monitoring-and-alerts)
- [Backup and recovery](#backup-and-recovery)
- [Daily report](#daily-report)
- [Technology](#technology)
- [Run it on your laptop](#run-it-on-your-laptop)
- [Build DEV](#build-dev)
- [Build PROD](#build-prod)
- [Repository layout](#repository-layout)
- [Documents](#documents)

## Results

These numbers were measured on PROD in December 2026.

| What                            | Target                  | Measured                                    |
| ------------------------------- | ----------------------- | ------------------------------------------- |
| Check-ins and check-outs        | 99.5% under 1 s         | 100% of 927 requests                        |
| Rebuild after losing the server | Under 30 minutes        | 8 min on 22 December, 12 min on 23 December |
| Data lost in a rebuild          | At most 1 hour          | 7 min 45 s on 22 December                   |
| Rollback of a bad release       | Automatic               | 1 min 10 s                                  |
| AWS cost                        | 12 to 15 USD (estimate) | 3.78 USD, read on 24 December at 8:54 AM    |

The tests behind these numbers are in the [Recovery Plan and Test Report](docs/07-recovery.md), the [Operations Runbook](docs/06-runbook.md#8-service-level-slo) and the [Cost Report](docs/08-cost-report.md).

## The application

Two kinds of people use GariGhor:

- **The caretaker** checks cars in and out at the gate and collects the fee in cash.
- **The owner** sets the rates, manages the site and the staff, and sees occupancy and revenue.

Drivers do not need an account. They can get a receipt by email.

![GariGhor application architecture](docs/architecture/garighor-application-architecture.png)

| Service         | Built with       | Port | What it does                           |
| --------------- | ---------------- | ---- | -------------------------------------- |
| web             | React, Vite      | 4173 | Gate screen and owner dashboard        |
| users-api       | Node.js, Express | 3001 | Sign-in, roles and tokens              |
| spaces-api      | Node.js, Express | 3002 | Capacity and free spaces               |
| sessions-api    | Python, FastAPI  | 3003 | Check-in and check-out                 |
| billing-api     | Python, FastAPI  | 3004 | Rates, fees and invoices               |
| notifier-worker | Python           | 3005 | Sends receipt emails in the background |

The ports are for the laptop. Each API has its own PostgreSQL database and cannot read the tables of another service.

**What happens at the gate**

1. At check-in, `sessions-api` asks `spaces-api` for a space and saves the visit. Two cars can never get the last space, and one plate can have only one open visit.
2. At check-out, `billing-api` calculates the fee and creates the invoice. Then the space is free again.
3. If the driver gave an email address, `billing-api` puts a message in Redis and `notifier-worker` sends the receipt. A slow mail server never holds up the gate.

## The infrastructure

[![GariGhor infrastructure](docs/architecture/garighor-architecture.png)](docs/architecture/garighor-architecture.png)

Click the diagram to open it in full size.

There are two environments. Both run k3s, a small Kubernetes distribution, and get the same images from the same Helm chart.

|                    | DEV                                 | PROD                                       |
| ------------------ | ----------------------------------- | ------------------------------------------ |
| Runs on            | Vagrant virtual machine on a laptop | One EC2 t3a.medium server in AWS Mumbai    |
| Created with       | Vagrant                             | Terraform                                  |
| Copies per service | 1                                   | 2                                          |
| Deployed           | After every merge to `main`         | By hand, after the release passed in DEV   |
| Address            | `https://localhost:8443`            | `https://` and the public IP of the server |
| Backups and export | No                                  | Yes                                        |

On AWS, all resources are created with Terraform. The code has three layers, so the server can be deleted and built again without touching the data:

| Layer       | What it creates                                                                               | Lifetime                   |
| ----------- | --------------------------------------------------------------------------------------------- | -------------------------- |
| `bootstrap` | S3 bucket for the Terraform state                                                             | The whole project          |
| `storage`   | Backup and raw data buckets, ECR repositories, secrets, log groups, the pipeline role         | The whole project          |
| `platform`  | Network, EC2 server, security group, IAM roles, alarms, uptime check, start and stop schedule | Can be rebuilt at any time |

To keep the cost low, there is no load balancer, NAT gateway or managed database. The server starts at 9:00 AM and stops at 7:00 PM on working days.

The main limit of this design is the single server. If it is lost, the site is down until it is rebuilt. The reasons are in [ADR 0001](docs/adr/0001-single-node-k3s.md), and the other known limits are in the [Technical Specification](docs/04-technical-specification.md#15-known-limits).

## Release pipeline

The pipeline runs on GitHub Actions.

1. **Pull request:** unit tests, lint, Semgrep, gitleaks and Trivy must pass before a merge to `main`.
2. **Merge:** the changed images are built, scanned and pushed to Amazon ECR.
3. **DEV:** the release is deployed to DEV and tested from sign-in to receipt email.
4. **Approval:** I start the workflow **Promote to PROD** and tick the approval box.
5. **PROD:** the same images that passed in DEV are deployed. If a pod does not start or the site check fails, the previous release comes back by itself.

GitHub signs in to AWS with a short-lived token (OIDC), so no AWS key is stored in GitHub.

## Security

- The server accepts traffic only on ports 443 and 80, and port 80 redirects to HTTPS.
- There is no SSH. Admin access goes through AWS Session Manager.
- Passwords are created by Terraform and kept in AWS Parameter Store, never in Git.
- Each pod gets only its own secrets. Network policies allow only the incoming connections that are needed.
- Every IAM role has only the permissions it uses, and a permissions boundary.
- Code, dependencies, configuration, images and the Git history are scanned in the pipeline.

Some monitoring images have findings with no fixed version yet. They are listed with the reason in [ADR 0011](docs/adr/0011-security-scanning.md).

## Monitoring and alerts

Prometheus collects the measurements and Grafana shows them on one dashboard: the parking site, the service level, the services and the server. Logs go to CloudWatch.

11 alert rules in Prometheus and 4 alarms in CloudWatch send an email when something needs attention. A Lambda function also checks the site from outside every 5 minutes during working hours, so there is an alert even when the whole server is down. The [Operations Runbook](docs/06-runbook.md#7-alerts) says what to do for each alert.

## Backup and recovery

All four databases are saved to S3 every hour while the server runs. When the server is lost, Terraform creates a new one, and the workflow **Restore PROD** installs the application and loads the newest backup.

I also broke PROD on purpose: single pods, a whole service, the database, the server and a release. Every part came back by itself. The steps and times are in the [Recovery Plan and Test Report](docs/07-recovery.md).

## Daily report

At 6:00 PM on working days, a job sends the new and changed visits and invoices to S3 and Databricks. At 6:30 PM, Databricks checks the data and builds the report:

- Cars checked out and revenue
- Average stay
- Peak and average occupancy
- Check-ins per hour

Number plates and email addresses do not appear in the report tables. Running a day again gives the same result, and the report can be built again from the raw files.

## Technology

| Area           | Tools                                                                                   |
| -------------- | --------------------------------------------------------------------------------------- |
| Application    | React, Node.js, Express, Python, FastAPI                                                |
| Data           | PostgreSQL, Redis                                                                       |
| Containers     | Docker, Kubernetes (k3s), Helm, Traefik                                                 |
| Infrastructure | Terraform, Vagrant, AWS                                                                 |
| AWS services   | EC2, VPC, S3, ECR, IAM, Systems Manager, CloudWatch, SNS, Lambda, EventBridge Scheduler |
| Pipeline       | GitHub Actions                                                                          |
| Security scans | Trivy, Semgrep, gitleaks                                                                |
| Monitoring     | Prometheus, Grafana, Alertmanager, Fluent Bit                                           |
| Daily report   | Databricks                                                                              |

## Run it on your laptop

This starts the full application on one computer. **You do not need an AWS account or any password from me.** The script creates its own passwords, and all images are built from public ones.

Kubernetes, monitoring and the daily report are not part of this setup. Run the commands in Git Bash on Windows, or in any Bash terminal on Linux and macOS.

**You need**

- Docker Desktop with Docker Compose v2, up and running
- Node.js 22 or newer
- Python 3.12 or newer
- Git, `curl` and `openssl` (Git Bash on Windows includes all three)

**1. Get the code**

```bash
git clone https://github.com/Adnan-Sarkar/garighor.git
cd garighor
```

**2. Start the application**

```bash
bash scripts/run-local.sh up
```

The first start takes a few minutes. The script creates a `.env` file with random passwords, starts PostgreSQL, Redis and Mailpit in Docker, and then starts the services. It ends with `GariGhor is running`.

**3. Sign in**

Show the user name and password of the owner:

```bash
grep OWNER_ .env
```

Open http://127.0.0.1:4173 and sign in. Receipt emails arrive in the test inbox at http://127.0.0.1:8025.

**4. Test it**

```bash
bash scripts/run-local.sh e2e
bash scripts/run-local.sh simulate 30
```

The first command checks a car in and out and looks for the receipt email. Every line must show `PASS`. The second sends 30 cars through the gate and lets 10 gates compete for the same car.

**5. Stop it**

```bash
bash scripts/run-local.sh down
```

Your data is kept. To start again, run step 2.

**If something does not work**

```bash
bash scripts/run-local.sh status
bash scripts/run-local.sh logs sessions-api
```

The first command shows which services are running. The second shows the log of one service; press `Ctrl+C` to leave it.

| Message                                 | What to do                                                        |
| --------------------------------------- | ----------------------------------------------------------------- |
| `Docker is not running`                 | Start Docker Desktop, wait until it is ready, and try again       |
| `Node.js 22 or newer is required`       | Install a newer Node.js and open a new terminal                   |
| `Python 3.12 or newer is required`      | Install a newer Python and open a new terminal                    |
| `<service> did not become ready`        | Read the last log lines, fix the cause and start again            |
| `web did not become ready`              | Open `.run/web-build.log`. It shows why the web app was not built |
| `the site is full` during the e2e check | Check a car out in the web app and run the check again            |

## Build DEV

**You need** VirtualBox, Vagrant and kubectl, and access to this project's AWS account and GitHub repository. The images and passwords for DEV come from AWS.

1. Create the virtual machine with k3s:

   ```bash
   cd infra/vagrant
   vagrant up
   ```

2. Copy the cluster login to the laptop and install the GitHub runner. The commands are in the runbook, [Rebuild DEV](docs/06-runbook.md#52-rebuild-dev), from step 2.
3. Run the workflow **CI** on `main`. It deploys the application to DEV and tests it.

Result: the site opens at `https://localhost:8443`. The browser shows a warning because the project uses its own certificate.

## Build PROD

**You need** Terraform 1.11 or newer, access to this project's AWS account and GitHub repository, and the AWS CLI with a profile named `garighor`.

The layers `bootstrap` and `storage` already exist, so only the server is created here. To use your own AWS account, start with [this section of the runbook](docs/06-runbook.md#53-build-everything-in-a-new-aws-account). It needs changes to the code and was not tested from start to end.

1. Enter the email address for alerts:

   ```bash
   cd infra/terraform/platform
   cp terraform.tfvars.example terraform.tfvars
   ```

   Open `terraform.tfvars` and set a real address. Git ignores this file.

2. Create the server and the network:

   ```bash
   export AWS_PROFILE=garighor
   terraform init
   terraform apply
   ```

3. Confirm the subscription in the email from AWS. Without this, no alert emails arrive.
4. In GitHub, open **Actions**, select **Restore PROD** and click **Run workflow**. Type `RESTORE-PROD` and leave the other fields empty. This installs the application and loads the newest backup in about 6 minutes.
5. Show the IP address and open `https://` and this address in the browser:

   ```bash
   terraform output app_public_ip
   ```

For every later release, use the workflow **Promote to PROD**. Start, stop, rollback and all other tasks are in the [Operations Runbook](docs/06-runbook.md).

## Repository layout

```text
.
├── .github/workflows/   CI, Promote to PROD and Restore PROD
├── data/databricks/     Daily report: job, data checks and dashboard
├── docs/                Project documents, decision records and diagrams
├── infra/
│   ├── grafana/         Image on top of the official one
│   ├── helm/garighor/   Helm chart for the application, data stores and monitoring
│   ├── k3s/             k3s installation
│   ├── mailpit/         Image on top of the official one
│   ├── postgres/        Image on top of the official one
│   ├── redis/           Image on top of the official one
│   ├── terraform/       AWS resources: bootstrap, storage and platform
│   └── vagrant/         DEV virtual machine
├── scripts/             Local run, deploy, restore, tests and simulator
├── services/            The four APIs and the notifier worker
├── web/                 Web application
└── compose.yaml         PostgreSQL, Redis and Mailpit for the laptop
```

## Documents

| Document                                                      | What it answers                                  |
| ------------------------------------------------------------- | ------------------------------------------------ |
| [Business Requirements](docs/01-brd.md)                       | What does the parking site need?                 |
| [Work Breakdown Structure](docs/02-wbs.md)                    | What work was done, and when?                    |
| [Project Plan](docs/03-project-plan.md)                       | How was the project planned?                     |
| [Technical Specification](docs/04-technical-specification.md) | How is every part built?                         |
| [Decision Records](docs/adr/README.md)                        | Why was each tool or design chosen?              |
| [Operations Runbook](docs/06-runbook.md)                      | How do I run it, and what do I do for an alert?  |
| [Recovery Plan and Test Report](docs/07-recovery.md)          | How is it restored, and what did the tests show? |
| [Cost Report](docs/08-cost-report.md)                         | What does it cost?                               |
| [Release Declaration](docs/09-release-declaration.md)         | What is in PROD, and what are the known issues?  |

Work is tracked in Redmine. Every commit names its ticket, for example `refs #659236`.

## Author

Adnan Sarkar · [github.com/Adnan-Sarkar](https://github.com/Adnan-Sarkar)
