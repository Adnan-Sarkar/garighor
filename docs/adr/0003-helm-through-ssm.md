# ADR 0003: Deploy with Helm through SSM Run Command

| Item    | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Version | 1.7                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Date    | 22 December 2026                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| Redmine | #659097, #660635, #659154, #659159, #659211, #663915, #664291, #664294                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Changes | **1.1:** version added to the header; the decision is unchanged<br>**1.2:** one chart for the whole application instead of one chart per part<br>**1.3:** chart stored in ECR, deploy sent by the CI role, Helm 4 `--rollback-on-failure`<br>**1.4:** the PROD deploy workflow is now Promote to PROD, started with an approval box<br>**1.5:** smoke check through the ingress after every normal PROD deploy<br>**1.6:** a failed smoke check rolls back to the previous release by itself<br>**1.7:** status set to Accepted after approval at Checkpoint 1 |

## Context

Releases must reach PROD automatically, as the same build that passed DEV, and a bad release must be rolled back without downtime (must-have 4). The PROD server has no SSH and only ports 80 and 443 open. Memory on the server is limited.

## Options

| Option                             | For                                                                                              | Against                                   |
| ---------------------------------- | ------------------------------------------------------------------------------------------------ | ----------------------------------------- |
| Argo CD (GitOps)                   | Pull-based, self-healing                                                                         | About 400 MB more memory on a 4 GB server |
| kubectl apply with plain manifests | Simple                                                                                           | No release history or automatic rollback  |
| SSH into the server                | Familiar                                                                                         | Opens port 22, against the security plan  |
| Helm through SSM Run Command       | Release history, automatic rollback on failure; SSM needs no open port and is an allowed service | Deploy depends on SSM being reachable     |

## Decision

Package the whole application, its six parts and its data stores, as one Helm chart (`infra/helm/garighor`) with DEV and PROD values, installed as one release. Deploy to PROD with `helm upgrade --rollback-on-failure` run on the server through SSM Run Command. The chart is stored in ECR as an OCI artifact and downloaded by the server role; the CI role sends the Run Command from the Promote to PROD workflow.

## Why

- `--rollback-on-failure` (the Helm 4 name of `--atomic`) rolls a release back automatically when pods do not become healthy; `helm rollback` returns to any earlier release.
- No inbound port beyond 80 and 443 is needed for deployment.
- The same chart is used in DEV and PROD; only values differ.
- The parts are built and released together from one repository, so one release gives one upgrade and one rollback for the whole application.

## Consequences

- Each deploy is logged in SSM, which also serves as evidence.
- The CI role may send SSM Run Command only with the `AWS-RunShellScript` document and only to the Owner-tagged server (ADR 0008). Trainee IAM users may not send Run Commands, so PROD deploys always go through the pipeline.
- The chart repository has immutable tags, so every chart change needs a new chart version (ADR 0015).
- Healthy pods do not prove that the site works, for example after a wrong ingress setting. After every normal deploy, `scripts/smoke-check.sh` reads the site through the ingress; if it fails, the script rolls back to the previous Helm revision at once and checks the site again, and the deploy is marked as failed. This keeps the time users see errors short without a second Promote run.
