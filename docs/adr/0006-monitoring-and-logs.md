# ADR 0006: Monitor with Prometheus and Grafana, keep logs in CloudWatch

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.1 |
| Date | 5 December 2026 |
| Redmine | #659097, #660635 |
| Changes | 1.1: version added to the header; the decision is unchanged |

## Context

Must-have 5 requires the health of every service, alerts when something breaks and a measured service level. Prometheus inside the cluster cannot report the server itself going down.

## Options

| Option | For | Against |
| ------ | --- | ------- |
| CloudWatch only | No components in the cluster | Weak per-service metrics and dashboards |
| Prometheus, Grafana and Loki | All in the cluster | Loki adds memory on a 4 GB server |
| Prometheus, Grafana, Alertmanager, plus CloudWatch Logs and an EC2 alarm | Full service metrics; logs and server alarm outside the server | Two places to look |

## Decision

Run Prometheus, Grafana and Alertmanager in the cluster, with dashboards and alert rules as code. Alertmanager sends alerts to an SNS topic with an email subscription. Send container logs to CloudWatch Logs, kept 7 days, and add a CloudWatch alarm on the EC2 status check to the same topic.

## Why

- Every service and the SLO are visible in one place.
- Logs and the server alarm survive a server failure.
- Grafana stays private and is reached through SSM Session Manager port forwarding.

## Consequences

- Prometheus retention is kept short to save memory and disk.
- The log forwarder is chosen in WBS 2.4.4.
