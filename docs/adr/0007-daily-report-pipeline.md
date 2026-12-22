# ADR 0007: Build the daily report in Databricks from a pushed export

| Item    | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Status  | Proposed, for approval at Checkpoint 1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Version | 1.6                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| Date    | 22 December 2026                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Redmine | #659097, #660635, #659217, #659218, #659219, #663922, #659231                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Changes | 1.1: version added to the header; the decision is unchanged; 1.2: the export job uses the server role, because the boundary does not allow a separate export role; 1.3: the export job uploads the files to the volume with the Databricks token from Parameter Store and never replaces a file there; 1.4: the Databricks job runs on its own schedule at 18:30 instead of being started by the export job, and the data checks are kept in a rulebook; 1.5: the job skips the 25 December holiday, and a day without visits is recorded as a warning; 1.6: the job steps run once, with serverless auto-optimization turned off, and the re-run and rebuild from raw were tested |

## Context

Must-have 8 requires a daily business report with data checks, safe re-runs, failure alerts and raw data kept. The Data Engineering guideline requires Databricks Free Edition and says the platform must push data, because Databricks cannot read the S3 bucket. The server stops every evening.

## Options

| Option                                              | For                                       | Against                                      |
| --------------------------------------------------- | ----------------------------------------- | -------------------------------------------- |
| Apache Airflow                                      | Full scheduler                            | Heavy; not needed for one daily job          |
| Report inside Grafana                               | No new tool                               | Does not meet the Data Engineering guideline |
| Export CronJob, raw files in S3, push to Databricks | Matches the guideline; no extra scheduler | Depends on the Free Edition quota            |

## Decision

A Kubernetes CronJob runs at 18:00 Asia/Dhaka, exports the day's changed records, writes them unchanged to `trainee-30243-garighor-s3-data-raw/<entity>/date=YYYY-MM-DD/`, and uploads the same files to a Unity Catalog volume. A Databricks job runs at 18:30 on working days with the date as a parameter and builds bronze, silver and gold tables with data checks, MERGE on business keys and a dashboard. Everything is defined as a Databricks Asset Bundle.

## Why

- Runs before the 19:00 shutdown.
- Raw data is never changed, so any report can be rebuilt.
- MERGE and the date parameter make re-runs and backfills safe.

## Consequences

- The Databricks token is stored in Parameter Store at `/trainee-30243/garighor/databricks-token`. Terraform creates the parameter with a placeholder and the token is put in with the AWS CLI, so it never reaches the Terraform state. The server role may read this one parameter.
- The upload to the volume uses `overwrite=false`, so, as in S3, a file that is already there is kept and never replaced.
- The export job was planned with its own role, `trainee-30243-garighor-role-export`. The permissions boundary has no `sts:AssumeRole`, so the server role cannot assume another role (ADR 0013). The job therefore uses the server role through host networking, like the backup job, and the server role only gets list, read and add rights on the raw data bucket, with no delete. Ordinary application pods still cannot reach the server role (IMDSv2, hop limit 1).
- The job reads the databases in a read-only session (`default_transaction_read_only`) instead of a separate read-only login, so no new database user or secret is needed.
- Each file name carries the run time and an existing file is never replaced, so raw data is never changed. A row changed twice can appear in two files; silver keeps one row per id.
- The Databricks job has its own schedule at 18:30, 30 minutes after the export, instead of being started by the export job. The server needs no extra permission or token use, and the report still runs if the server stopped early; a missing or late export makes the job fail at the bronze file check.
- On 25 December the server does not run (ADR 0010), so there is no export; the job's first step checks the `holiday` parameter and skips the run that day instead of failing. A working day without visits still gets an export file and is recorded as a warning (`visits_not_empty`), not a failure.
- The data checks are listed in a rulebook, `data/databricks/rules/data_quality_rules.json`, instead of in the code. Each rule has a name, a severity and a description, and every result is stored in `dq_check_results`, so the checks of each day can be shown later.
- Serverless auto-optimization runs a failed step again even with `max_retries: 0`, which ran the failed step twice on 18 December. Each step therefore has `disable_auto_optimization: true`, so a failed check runs once and sends one email. A re-run of 21 December and a rebuild of 17, 18 and 21 December from raw on 22 December gave the same numbers; the steps are in `docs/06-runbook.md`.
