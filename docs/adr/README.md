# Decision records

| Item | Value |
| ---- | ----- |
| Version | 1.1 |
| Date | 5 December 2026 |
| Redmine | #659097, #660635 |
| Changes | 1.1: version and date added to the header |

Each important choice has a short record: context, options, decision, why and consequences.

| ADR | Decision | Status |
| --- | -------- | ------ |
| [0001](0001-single-node-k3s.md) | Run Kubernetes as single-node k3s in DEV and PROD | Proposed |
| [0002](0002-terraform-for-aws.md) | Build AWS with Terraform and DEV with Vagrant | Proposed |
| [0003](0003-helm-through-ssm.md) | Deploy with Helm through SSM Run Command | Proposed |
| [0004](0004-postgres-in-cluster.md) | Run one Postgres in the cluster with a database per service | Proposed |
| [0005](0005-secrets-in-parameter-store.md) | Keep secrets in SSM Parameter Store | Proposed |
| [0006](0006-monitoring-and-logs.md) | Monitor with Prometheus and Grafana, keep logs in CloudWatch | Proposed |
| [0007](0007-daily-report-pipeline.md) | Build the daily report in Databricks from a pushed export | Proposed |
| [0008](0008-ci-cd-tool.md) | Use GitHub Actions for CI/CD, with Jenkins as fallback | Proposed |
| [0009](0009-repository-workflow.md) | Protect main and merge through pull requests | Proposed |
| [0010](0010-server-schedule.md) | Stop and start the server on a schedule | Proposed |
| [0011](0011-security-scanning.md) | Scan code, dependencies, configuration and images in the pipeline | Proposed |
