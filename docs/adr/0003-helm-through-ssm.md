# ADR 0003: Deploy with Helm through SSM Run Command

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.2 |
| Date | 9 December 2026 |
| Redmine | #659097, #660635, #659154 |
| Changes | 1.1: version added to the header; the decision is unchanged; 1.2: one chart for the whole application instead of one chart per part |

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

Package the whole application, its six parts and its data stores, as one Helm chart (`infra/helm/garighor`) with DEV and PROD values, installed as one release. Deploy to PROD with `helm upgrade --atomic` run on the server through SSM Run Command.

## Why

- `--atomic` rolls a release back automatically when pods do not become healthy; `helm rollback` returns to any earlier release.
- No inbound port beyond 80 and 443 is needed for deployment.
- The same chart is used in DEV and PROD; only values differ.
- The parts are built and released together from one repository, so one release gives one `--atomic` upgrade and one rollback for the whole application.

## Consequences

- Each deploy is logged in SSM, which also serves as evidence.
- The pipeline needs permission to call SSM Run Command (see ADR 0008).
