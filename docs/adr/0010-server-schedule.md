# ADR 0010: Stop and start the server on a schedule

| Item    | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 1                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| Version | 1.6                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Date    | 23 December 2026                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| Redmine | #659097, #660635, #659161, #659169, #663914, #664294, #659235                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Changes | **1.1:** version added to the header; the decision is unchanged<br>**1.2:** resource names, the tagged schedule group and the one-time stops on weekday holidays added<br>**1.3:** the schedule group moved to the storage layer<br>**1.4:** no start on the 25 December holiday (start schedule with an end date and a second start schedule from 26 December)<br>**1.5:** status set to Accepted after approval at Checkpoint 1<br>**1.6:** reason for the schedule group layer updated |

## Context

Must-have 9 requires low cost. The AWS guideline requires the server to stop at the end of every working day and start the next working day, automated, with the platform coming back healthy by itself.

## Options

| Option                                           | For                                            | Against                       |
| ------------------------------------------------ | ---------------------------------------------- | ----------------------------- |
| Manual stop and start                            | No setup                                       | Easy to forget; not automated |
| Lambda function on a schedule                    | Flexible                                       | Code to write and maintain    |
| EventBridge Scheduler calling EC2 start and stop | Allowed service; no code; defined in Terraform | Fixed times                   |

## Decision

EventBridge Scheduler starts the server at 09:00 and stops it at 19:00 Asia/Dhaka, Monday to Friday. The daily export runs at 18:00, before the stop. k3s, Postgres and every workload start automatically when the server starts.

The schedules call EC2 directly and are created by Terraform in `infra/terraform/platform/scheduler.tf`. Their schedule group is created in `infra/terraform/storage/scheduler-group.tf`, because the trainee access policy did not allow deleting a group when it was built, and a rebuild of `platform/` must run without errors (ADR 0012):

| Resource       | Name                                                  | What it does                                                                                                             |
| -------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Schedule group | `trainee-30243-garighor-schedulegroup-server`         | Holds the server schedules and carries the project tags, because a schedule cannot have tags                             |
| Schedule       | `trainee-30243-garighor-schedule-start`               | `cron(0 9 ? * MON-FRI *)`; starts the server; ends before 25 December 2026 (`end_date`)                                  |
| Schedule       | `trainee-30243-garighor-schedule-start-after-holiday` | `cron(0 9 ? * MON-FRI *)`; starts the server from 26 December 2026 (`start_date`)                                        |
| Schedule       | `trainee-30243-garighor-schedule-stop`                | `cron(0 19 ? * MON-FRI *)`; stops the server                                                                             |
| Schedule       | `trainee-30243-garighor-schedule-holiday-<yyyymmdd>`  | One-time stop at 09:15 on a weekday holiday: 16 and 25 December 2026; on 25 December only a safety net                   |
| IAM role       | `trainee-30243-garighor-role-scheduler`               | Trainee permissions boundary; trusted only by EventBridge Scheduler in this account; may start and stop only this server |

If an EC2 call fails, the schedule retries up to 5 times within one hour.

## Why

- The server runs about 10 hours on working days instead of all month.
- The Friday 19:00 stop keeps the server off for the whole weekend.
- Holidays are automated too: on 25 December no start schedule is active, so the server stays off the whole day.
- The schedule is in code and is destroyed with everything else at handover.

## Consequences

- The public IP changes on every start, because Elastic IPs are not allowed.
- Stops before weekends and holidays are recorded in Redmine.
- On 16 December the 09:00 start still ran, so the server ran from 09:00:31 until the 09:15:37 stop. Since version 1.4 the start schedules skip the 25 December holiday, and the server does not run that day.
- A new holiday needs its own gap between start schedules (`end_date` and `start_date`) and an entry in the `holidays` list in `scheduler.tf`, applied with Terraform.
