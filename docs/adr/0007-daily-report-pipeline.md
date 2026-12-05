# ADR 0007: Build the daily report in Databricks from a pushed export

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.1 |
| Date | 5 December 2026 |
| Redmine | #659097, #660635 |
| Changes | 1.1: version added to the header; the decision is unchanged |

## Context

Must-have 8 requires a daily business report with data checks, safe re-runs, failure alerts and raw data kept. The Data Engineering guideline requires Databricks Free Edition and says the platform must push data, because Databricks cannot read the S3 bucket. The server stops every evening.

## Options

| Option | For | Against |
| ------ | --- | ------- |
| Apache Airflow | Full scheduler | Heavy; not needed for one daily job |
| Report inside Grafana | No new tool | Does not meet the Data Engineering guideline |
| Export CronJob, raw files in S3, push to Databricks | Matches the guideline; no extra scheduler | Depends on the Free Edition quota |

## Decision

A Kubernetes CronJob runs at 18:00 Asia/Dhaka, exports the day's changed records, writes them unchanged to `trainee-30243-garighor-s3-data-raw/<entity>/date=YYYY-MM-DD/`, uploads the same files to a Unity Catalog volume and starts the Databricks job with the date as a parameter. The job builds bronze, silver and gold tables with data checks, MERGE on business keys and a dashboard. Everything is defined as a Databricks Asset Bundle.

## Why

- Runs before the 19:00 shutdown.
- Raw data is never changed, so any report can be rebuilt.
- MERGE and the date parameter make re-runs and backfills safe.

## Consequences

- The Databricks token is stored in Parameter Store.
- The export job uses its own role, `trainee-30243-garighor-role-export`, limited to writing the raw data bucket and reading the Databricks token, as the Data Engineering guideline requires. The job assumes this role from the server's role; ordinary application pods cannot reach the server's role (IMDSv2, hop limit 1).
