# ADR 0006: Monitor with Prometheus and Grafana, keep logs in CloudWatch

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.2 |
| Date | 10 December 2026 |
| Redmine | #659097, #660635, #659160 |
| Changes | 1.1: version added to the header; the decision is unchanged; 1.2: log forwarder chosen: Fluent Bit in the Helm chart (WBS 2.4.4) |

## Context

Must-have 5 requires the health of every service, alerts when something breaks and a measured service level. Prometheus inside the cluster cannot report the server itself going down.

On the server, k3s writes the container logs to `/var/log/containers`, readable by root only. The server's IAM role can be reached only from the host network (IMDSv2 with hop limit 1, set in `infra/terraform/platform/ec2.tf`), so ordinary pods cannot use it.

## Options

| Option | For | Against |
| ------ | --- | ------- |
| CloudWatch only | No components in the cluster | Weak per-service metrics and dashboards |
| Prometheus, Grafana and Loki | All in the cluster | Loki adds memory on a 4 GB server |
| Prometheus, Grafana, Alertmanager, plus CloudWatch Logs and an EC2 alarm | Full service metrics; logs and server alarm outside the server | Two places to look |

### Log forwarder (WBS 2.4.4)

| Option | For | Against |
| ------ | --- | ------- |
| CloudWatch agent installed on the server at boot | AWS's own agent | Outside Kubernetes and the deploy pipeline; changed only by rebuilding the server; uses more memory |
| Fluent Bit pod in the Helm chart | Deployed, updated and rolled back with the app through the pipeline; small memory use; sends each part to its own log group | Needs root and host networking (see Consequences) |

Images checked with Trivy 0.74.0 (HIGH and CRITICAL, fixable only, vulnerability database of 9 December 2026) on 10 December 2026:

| Image | Result |
| ----- | ------ |
| `fluent/fluent-bit:5.2.1` (official) | 3 findings in Debian packages (openssl, zstd); the image is distroless, so a thin layer cannot update them |
| `public.ecr.aws/aws-observability/aws-for-fluent-bit:stable` (2.34.3) | Clean, but runs the old Fluent Bit 1.9.10 |
| `public.ecr.aws/aws-observability/aws-for-fluent-bit:3.5.12` | Clean; runs Fluent Bit 5.1.5 |

## Decision

Run Prometheus, Grafana and Alertmanager in the cluster, with dashboards and alert rules as code. Alertmanager sends alerts to an SNS topic with an email subscription. Send container logs to CloudWatch Logs, kept 7 days, and add a CloudWatch alarm on the EC2 status check to the same topic.

The log forwarder is Fluent Bit, from AWS for Fluent Bit 3.5.12 pinned by digest, running as one DaemonSet pod on PROD (`infra/helm/garighor/templates/fluent-bit.yaml`, turned on in `values-prod.yaml`). It reads `/var/log/containers/*_garighor_*.log` and sends each part's lines to its own log group, `/trainee-30243/garighor/<part>`, with one log stream per pod (`pod/<pod name>`). The nine log groups are created by Terraform in `storage/` with 7-day retention (ADR 0012); Fluent Bit cannot create groups.

## Why

- Every service and the SLO are visible in one place.
- Logs and the server alarm survive a server failure.
- Grafana stays private and is reached through SSM Session Manager port forwarding.
- Fluent Bit ships through the same pipeline as the app and can be rolled back with it; its settings were checked with `fluent-bit --dry-run` before the first deploy.
- AWS for Fluent Bit 3.5.12 is the only checked image that is both clean and current, and it needs no login to pull.

## Consequences

- Prometheus retention is kept short to save memory and disk.
- Fluent Bit uses host networking to reach the server role. Trivy reports this as KSV-0009; the exception is recorded with an inline ignore in the template. The hop limit stays 1, so app pods still cannot use the role.
- Fluent Bit runs as root because the log files are root-only (mode 0640), with a read-only root file system, no Linux capabilities, no Kubernetes API token and `/var/log` mounted read-only. It has no probes; Kubernetes restarts it if it stops.
- DEV has no AWS role, so DEV logs stay in the cluster and are read with `kubectl logs`.
- A new Fluent Bit release means updating the tag and digest in `values.yaml`, then scanning again.
