# Decision records

| Item    | Value                                                                                                                                                      |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Version | 1.5                                                                                                                                                        |
| Date    | 18 December 2026                                                                                                                                           |
| Redmine | #659097, #660635, #659141, #661554, #659214, #663744                                                                                                       |
| Changes | 1.1: version and date added to the header; 1.2: ADR 0012 to 0015 added; 1.3: ADR 0016 added; 1.4: ADR 0016 title now includes Grafana; 1.5: ADR 0017 added |

Each important choice has a short record: context, options, decision, why and consequences.

| ADR                                        | Decision                                                                             | Status   |
| ------------------------------------------ | ------------------------------------------------------------------------------------ | -------- |
| [0001](0001-single-node-k3s.md)            | Run Kubernetes as single-node k3s in DEV and PROD                                    | Proposed |
| [0002](0002-terraform-for-aws.md)          | Build AWS with Terraform and DEV with Vagrant                                        | Proposed |
| [0003](0003-helm-through-ssm.md)           | Deploy with Helm through SSM Run Command                                             | Proposed |
| [0004](0004-postgres-in-cluster.md)        | Run one Postgres in the cluster with a database per service                          | Proposed |
| [0005](0005-secrets-in-parameter-store.md) | Keep secrets in SSM Parameter Store                                                  | Proposed |
| [0006](0006-monitoring-and-logs.md)        | Monitor with Prometheus and Grafana, keep logs in CloudWatch                         | Proposed |
| [0007](0007-daily-report-pipeline.md)      | Build the daily report in Databricks from a pushed export                            | Proposed |
| [0008](0008-ci-cd-tool.md)                 | Use GitHub Actions for CI/CD, with Jenkins as fallback                               | Proposed |
| [0009](0009-repository-workflow.md)        | Protect main and merge through pull requests                                         | Proposed |
| [0010](0010-server-schedule.md)            | Stop and start the server on a schedule                                              | Proposed |
| [0011](0011-security-scanning.md)          | Scan code, dependencies, configuration and images in the pipeline                    | Proposed |
| [0012](0012-terraform-layers.md)           | Split the Terraform code into bootstrap, storage and platform layers                 | Proposed |
| [0013](0013-platform-network-security.md)  | Network and security choices for the PROD platform                                   | Proposed |
| [0014](0014-region-ap-south-1.md)          | Run all AWS resources in one region, ap-south-1 (Mumbai)                             | Proposed |
| [0015](0015-image-registry-ecr.md)         | Store container images in Amazon ECR                                                 | Proposed |
| [0016](0016-hardened-data-store-images.md) | Harden the Postgres, Redis, Mailpit and Grafana images on top of the official images | Proposed |
| [0017](0017-cpu-credits-unlimited.md)      | Run the PROD server with unlimited CPU credits                                       | Accepted |
