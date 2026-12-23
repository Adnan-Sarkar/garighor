# Decision records

| Item    | Value                                                                                                                                                                                                                                                                                         |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Version | 1.7                                                                                                                                                                                                                                                                                           |
| Date    | 23 December 2026                                                                                                                                                                                                                                                                              |
| Redmine | #659097, #660635, #659141, #661554, #659214, #663744, #664294, #663919                                                                                                                                                                                                                        |
| Changes | **1.1:** version and date added to the header<br>**1.2:** ADR 0012 to 0015 added<br>**1.3:** ADR 0016 added<br>**1.4:** ADR 0016 title now includes Grafana<br>**1.5:** ADR 0017 added<br>**1.6:** ADR 0001 to 0016 accepted after approval at Checkpoints 1 and 2<br>**1.7:** ADR 0018 added |

Each important choice has a short record: context, options, decision, why and consequences.

| ADR                                        | Decision                                                                             | Status   |
| ------------------------------------------ | ------------------------------------------------------------------------------------ | -------- |
| [0001](0001-single-node-k3s.md)            | Run Kubernetes as single-node k3s in DEV and PROD                                    | Accepted |
| [0002](0002-terraform-for-aws.md)          | Build AWS with Terraform and DEV with Vagrant                                        | Accepted |
| [0003](0003-helm-through-ssm.md)           | Deploy with Helm through SSM Run Command                                             | Accepted |
| [0004](0004-postgres-in-cluster.md)        | Run one Postgres in the cluster with a database per service                          | Accepted |
| [0005](0005-secrets-in-parameter-store.md) | Keep secrets in SSM Parameter Store                                                  | Accepted |
| [0006](0006-monitoring-and-logs.md)        | Monitor with Prometheus and Grafana, keep logs in CloudWatch                         | Accepted |
| [0007](0007-daily-report-pipeline.md)      | Build the daily report in Databricks from a pushed export                            | Accepted |
| [0008](0008-ci-cd-tool.md)                 | Use GitHub Actions for CI/CD, with Jenkins as fallback                               | Accepted |
| [0009](0009-repository-workflow.md)        | Protect main and merge through pull requests                                         | Accepted |
| [0010](0010-server-schedule.md)            | Stop and start the server on a schedule                                              | Accepted |
| [0011](0011-security-scanning.md)          | Scan code, dependencies, configuration and images in the pipeline                    | Accepted |
| [0012](0012-terraform-layers.md)           | Split the Terraform code into bootstrap, storage and platform layers                 | Accepted |
| [0013](0013-platform-network-security.md)  | Network and security choices for the PROD platform                                   | Accepted |
| [0014](0014-region-ap-south-1.md)          | Run all AWS resources in one region, ap-south-1 (Mumbai)                             | Accepted |
| [0015](0015-image-registry-ecr.md)         | Store container images in Amazon ECR                                                 | Accepted |
| [0016](0016-hardened-data-store-images.md) | Harden the Postgres, Redis, Mailpit and Grafana images on top of the official images | Accepted |
| [0017](0017-cpu-credits-unlimited.md)      | Run the PROD server with unlimited CPU credits                                       | Accepted |
| [0018](0018-https-own-certificate.md)      | Serve the site over HTTPS with our own certificate                                   | Accepted |
