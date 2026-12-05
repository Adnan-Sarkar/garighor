# ADR 0003: Deploy with Helm through SSM Run Command

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.1 |
| Date | 5 December 2026 |
| Redmine | #659097, #660635 |
| Changes | 1.1: version added to the header; the decision is unchanged |

## Context

Releases must reach PROD automatically, as the same build that passed DEV, and a bad release must be rolled back without downtime (must-have 4). The PROD server has no SSH and only ports 80 and 443 open. Memory on the server is limited.

## Options

| Option | For | Against |
| ------ | --- | ------- |
| Argo CD (GitOps) | Pull-based, self-healing | About 400 MB more memory on a 4 GB server |
| kubectl apply with plain manifests | Simple | No release history or automatic rollback |
| SSH into the server | Familiar | Opens port 22, against the security plan |
| Helm through SSM Run Command | Release history, `--atomic` rollback; SSM needs no open port and is an allowed service | Deploy depends on SSM being reachable |

## Decision

Package each part as a Helm chart with DEV and PROD values. Deploy to PROD with `helm upgrade --atomic` run on the server through SSM Run Command.

## Why

- `--atomic` rolls a release back automatically when pods do not become healthy; `helm rollback` returns to any earlier release.
- No inbound port beyond 80 and 443 is needed for deployment.
- The same charts are used in DEV and PROD; only values differ.

## Consequences

- Each deploy is logged in SSM, which also serves as evidence.
- The pipeline needs permission to call SSM Run Command (see ADR 0008).
