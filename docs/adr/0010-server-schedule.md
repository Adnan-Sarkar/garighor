# ADR 0010: Stop and start the server on a schedule

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.3 |
| Date | 11 December 2026 |
| Redmine | #659097, #660635, #659161, #659169 |
| Changes | 1.1: version added to the header; the decision is unchanged; 1.2: resource names, the tagged schedule group and the one-time stops on weekday holidays added; 1.3: the schedule group moved to the storage layer |

## Context

Must-have 9 requires low cost. The AWS guideline requires the server to stop at the end of every working day and start the next working day, automated, with the platform coming back healthy by itself.

## Options

| Option | For | Against |
| ------ | --- | ------- |
| Manual stop and start | No setup | Easy to forget; not automated |
| Lambda function on a schedule | Flexible | Code to write and maintain |
| EventBridge Scheduler calling EC2 start and stop | Allowed service; no code; defined in Terraform | Fixed times |

## Decision

EventBridge Scheduler starts the server at 09:00 and stops it at 19:00 Asia/Dhaka, Monday to Friday. The daily export runs at 18:00, before the stop. k3s, Postgres and every workload start automatically when the server starts.

The schedules call EC2 directly and are created by Terraform in `infra/terraform/platform/scheduler.tf`. Their schedule group is created in `infra/terraform/storage/scheduler-group.tf`, because the trainee access policy does not allow deleting a group, and a rebuild of `platform/` must run without errors (ADR 0012):

| Resource | Name | What it does |
| -------- | ---- | ------------ |
| Schedule group | `trainee-30243-garighor-schedulegroup-server` | Holds the server schedules and carries the project tags, because a schedule cannot have tags |
| Schedule | `trainee-30243-garighor-schedule-start` | `cron(0 9 ? * MON-FRI *)`; starts the server |
| Schedule | `trainee-30243-garighor-schedule-stop` | `cron(0 19 ? * MON-FRI *)`; stops the server |
| Schedule | `trainee-30243-garighor-schedule-holiday-<yyyymmdd>` | One-time stop at 09:15 on a weekday holiday: 16 and 25 December 2026 |
| IAM role | `trainee-30243-garighor-role-scheduler` | Trainee permissions boundary; trusted only by EventBridge Scheduler in this account; may start and stop only this server |

If an EC2 call fails, the schedule retries up to 5 times within one hour.

## Why

- The server runs about 10 hours on working days instead of all month.
- The Friday 19:00 stop keeps the server off for the whole weekend.
- Holidays are automated too: the one-time stop needs no manual change to the regular schedules.
- The schedule is in code and is destroyed with everything else at handover.

## Consequences

- The public IP changes on every start, because Elastic IPs are not allowed.
- Stops before weekends and holidays are recorded in Redmine.
- On a weekday holiday the server runs for about 15 minutes, from the 09:00 start until the 09:15 stop.
- A new holiday is added to the `holidays` list in `scheduler.tf` and applied with Terraform.
