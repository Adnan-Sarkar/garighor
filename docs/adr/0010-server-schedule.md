# ADR 0010: Stop and start the server on a schedule

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.1 |
| Date | 5 December 2026 |
| Redmine | #659097, #660635 |
| Changes | 1.1: version added to the header; the decision is unchanged |

## Context

Must-have 9 requires low cost. The AWS guideline requires the server to stop at the end of every working day and start the next working day, automated, with the platform coming back healthy by itself.

## Options

| Option | For | Against |
| ------ | --- | ------- |
| Manual stop and start | No setup | Easy to forget; not automated |
| Lambda function on a schedule | Flexible | Code to write and maintain |
| EventBridge Scheduler calling EC2 start and stop | Allowed service; no code; defined in Terraform | Fixed times |

## Decision

EventBridge Scheduler starts the server at 09:00 and stops it at 19:00 Asia/Dhaka on working days. The daily export runs at 18:00, before the stop. k3s, Postgres and every workload start automatically when the server starts.

## Why

- The server runs about 10 hours on working days instead of all month.
- The schedule is in code and is destroyed with everything else at handover.

## Consequences

- The public IP changes on every start, because Elastic IPs are not allowed.
- Stops before weekends and holidays are recorded in Redmine.
