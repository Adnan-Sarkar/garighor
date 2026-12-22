# ADR 0006: Monitor with Prometheus and Grafana, keep logs in CloudWatch

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.6 |
| Date | 22 December 2026 |
| Redmine | #659097, #660635, #659160, #659214, #659215, #663712, #663744, #664292 |
| Changes | 1.1: version added to the header; the decision is unchanged; 1.2: log forwarder chosen: Fluent Bit in the Helm chart (WBS 2.4.4); 1.3: how Prometheus, Alertmanager and Grafana are installed (WBS 3.2.1); 1.4: dashboard and alert rules as code, and the site checked from outside the server (WBS 3.2.2); 1.5: the ECR login renewal job also has a Kubernetes API token, and the credit alarm wording for unlimited mode (ADR 0017); 1.6: the CPU credit alarm watches the extra credits AWS bills instead of the credit balance |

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

### Installing Prometheus, Alertmanager and Grafana (WBS 3.2.1)

| Option | For | Against |
| ------ | --- | ------- |
| kube-prometheus-stack chart | Many ready dashboards and rules | Operator, node exporter and kube-state-metrics add memory and images on a 4 GB server shared with the app; many settings we would not use |
| Own templates in the GariGhor chart | Only three pods; every setting is in our repository and goes through the same pipeline, rollback and Trivy scan as the app | Dashboards and rules are written by us |

## Decision

Run Prometheus, Grafana and Alertmanager in the cluster, with dashboards and alert rules as code. Alertmanager sends alerts to an SNS topic with an email subscription. Send container logs to CloudWatch Logs, kept 7 days, and add a CloudWatch alarm on the EC2 status check to the same topic.

Prometheus, Alertmanager and Grafana are templates in the GariGhor chart (`infra/helm/garighor/templates/monitoring.yaml`), on both DEV and PROD: Prometheus 3.17.0 and Alertmanager 0.35.1 from their official images pinned by digest, and Grafana 13.4.0 as our own hardened image built by CI (`infra/grafana/Dockerfile`, ADR 0016). Prometheus finds the app pods through the Kubernetes API (a Role that may only read pods in the `garighor` namespace) and scrapes `/metrics` of every pod of the five services; the web part has no metrics page. Alert rules are in `infra/helm/garighor/files/prometheus-rules.yaml`. On PROD, Alertmanager sends to the SNS topic `trainee-30243-garighor-sns-alerts` with the server role (`sns:Publish` on that topic only); on DEV it has no AWS role, so alerts stay in Alertmanager. The Grafana admin password is a generated parameter in Parameter Store (ADR 0005).

The log forwarder is Fluent Bit, from AWS for Fluent Bit 3.5.12 pinned by digest, running as one DaemonSet pod on PROD (`infra/helm/garighor/templates/fluent-bit.yaml`, turned on in `values-prod.yaml`). It reads `/var/log/containers/*_garighor_*.log` and sends each part's lines to its own log group, `/trainee-30243/garighor/<part>`, with one log stream per pod (`pod/<pod name>`). The twelve log groups (nine parts plus Prometheus, Alertmanager and Grafana) are created by Terraform in `storage/` with 7-day retention (ADR 0012); Fluent Bit cannot create groups.

The dashboard is one JSON file, `infra/helm/garighor/files/dashboards/garighor-overview.json`, loaded by Grafana's file provider from the `grafana-dashboards` ConfigMap; browser changes cannot be saved, so the repository is the only source. It is written for a reader who does not know the system, in eight numbered sections. With no node exporter, server CPU, memory and CPU credits are not in Prometheus; they are watched from outside by CloudWatch instead. Because Prometheus, Alertmanager and Grafana stop with the server, `infra/terraform/platform/monitoring.tf` adds checks that AWS runs outside it, all emailing the same SNS topic: alarms on the EC2 status check and low CPU credits, and an uptime check (a Lambda run by EventBridge Scheduler every 5 minutes in working hours) that opens the site from the internet, with an alarm when it fails twice in a row. Their state is on the CloudWatch Alarms page; no CloudWatch dashboard is added, to save its monthly fee.

## Why

- Every service and the SLO are visible in one place.
- Logs, the server alarms and the uptime check survive a server failure, so the owner hears about an outage even when Grafana is down.
- Grafana stays private and is reached through SSM Session Manager port forwarding (PROD: port 30300 on the server, which the security group keeps closed; DEV: `kubectl port-forward`).
- Fluent Bit ships through the same pipeline as the app and can be rolled back with it; its settings were checked with `fluent-bit --dry-run` before the first deploy.
- AWS for Fluent Bit 3.5.12 is the only checked image that is both clean and current, and it needs no login to pull.

## Consequences

- Prometheus keeps 7 days of metrics, at most 1.5 GB, on its own volume, to save memory and disk.
- Accepted Trivy finding: Alertmanager 0.35.1, the newest release, has one HIGH finding (CVE-2026-78661) in the HTML parser of `golang.org/x/net` 0.61.0. In Alertmanager this parser is used only by the Telegram notifier (`notify/telegram/telegram.go`); GariGhor sends only through SNS, and port 9093 is not reachable from outside. Alertmanager's main branch already uses the fixed library (0.64.0), so the image is updated when the next release ships. Recorded in ADR 0011.
- Alertmanager on PROD uses host networking to reach the server role, as Fluent Bit does (KSV-0009, inline ignore in the template). Its port 9093 is not open in the security group.
- Prometheus has a Kubernetes API token, limited to reading pods in its namespace. The `ecr-refresh` job (PROD only) has one too, limited to patching the `ecr-pull` Secret. No other GariGhor pod has a token.
- A restore (recovery mode) starts without monitoring; the final upgrade of the restore turns it on again.
- A new Prometheus, Alertmanager or Grafana release means updating the tag and digest in `values.yaml`, then scanning again.
- Fluent Bit uses host networking to reach the server role. Trivy reports this as KSV-0009; the exception is recorded with an inline ignore in the template. The hop limit stays 1, so app pods still cannot use the role.
- Fluent Bit runs as root because the log files are root-only (mode 0640), with a read-only root file system, no Linux capabilities, no Kubernetes API token and `/var/log` mounted read-only. It has no probes; Kubernetes restarts it if it stops.
- DEV has no AWS role, so DEV logs stay in the cluster and are read with `kubectl logs`.
- The uptime check runs only in working hours and skips planned stops and the first 15 minutes after a start, so it costs almost nothing and does not alarm at night. During a release the site can be down for a few minutes; if that lasts two checks, the site-down alarm emails, which is intended.
- The uptime Lambda has no X-Ray tracing (Trivy AWS-0066, LOW; Semgrep `aws-lambda-x-ray-tracing-not-active`; both accepted in ADR 0011): tracing needs `xray:PutTraceSegments`, which the trainee boundary does not allow. Its result and logs are in CloudWatch.
- The server runs in unlimited CPU credit mode (ADR 0017), so it keeps full speed when credits run out and a low credit balance is normal. The CPU alarm (`-alarm-cpu-credits-charged`) watches `CPUSurplusCreditsCharged` instead: it fires only when AWS bills extra credits, which is the signal to check what used the CPU.
- A new Fluent Bit release means updating the tag and digest in `values.yaml`, then scanning again.
