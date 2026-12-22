# Operations Runbook

| Item    | Value                                                                                                       |
| ------- | ----------------------------------------------------------------------------------------------------------- |
| Project | GariGhor                                                                                                    |
| Version | 1.0                                                                                                         |
| Date    | 22 December 2026                                                                                            |
| Author  | Adnan Sarkar (trainee-30243)                                                                                |
| Redmine | #659231                                                                                                     |
| Changes | 1.0: first version with the daily report part: data flow, re-run, backfill, failed day and rebuild from raw |
| Status  | For client review                                                                                           |

## Contents

| Section                                                                                   | What it covers                                     |
| ----------------------------------------------------------------------------------------- | -------------------------------------------------- |
| [1. Purpose](#1-purpose)                                                                  | What this runbook is for                           |
| [2. Daily report data flow](#2-daily-report-data-flow)                                    | From the gate to the dashboard, with times         |
| [3. Check a day](#3-check-a-day)                                                          | Was the day exported, loaded and checked           |
| [4. Re-run a day](#4-re-run-a-day)                                                        | Run one day again                                  |
| [5. Backfill missed days](#5-backfill-missed-days)                                        | Run several days, oldest first                     |
| [6. Fix a failed day](#6-fix-a-failed-day)                                                | What each failure means and what to do             |
| [7. Rebuild bronze, silver and gold from raw](#7-rebuild-bronze-silver-and-gold-from-raw) | Drop the tables and load everything again          |
| [8. Tests on 22 December 2026](#8-tests-on-22-december-2026)                              | Re-run, failed check and rebuild, with the numbers |

## 1. Purpose

This runbook says how to operate GariGhor day to day. This version covers the daily report: how the data flows, how to check a day, re-run or backfill days, fix a failed day and rebuild the report tables from the raw files. The design is in section 13 of the technical specification and in ADR 0007. Recovery of the PROD server is in the Recovery Plan and Test Report (`docs/07-recovery.md`).

All times are Asia/Dhaka. Laptop commands run in Git Bash; `databricks bundle` commands run in `data/databricks`.

## 2. Daily report data flow

```mermaid
flowchart LR
    gate["Gate app<br/>sessions_db, billing_db"] -->|"18:00 export CronJob<br/>rows changed since the last export"| s3["S3 raw bucket<br/>visits, invoices<br/>date=YYYY-MM-DD/"]
    gate -->|"same files, overwrite=false"| vol["Databricks volume<br/>workspace.garighor.raw"]
    vol -->|"18:30 job, run_date"| bronze["bronze_visits<br/>bronze_invoices"]
    bronze -->|"MERGE on id"| silver["silver_visits<br/>silver_invoices"]
    silver -->|"days touched"| gold["gold_daily_summary<br/>gold_hourly"]
    gold --> dash["Dashboard<br/>GariGhor Daily Parking Report"]
    bronze -.-> dq["dq_check_results"]
    silver -.-> dq
    gold -.-> dq
```

| Step   | When                    | What it does                                                                                                                                    | If it goes wrong                                     |
| ------ | ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| Export | 18:00, Monday to Friday | PROD CronJob `export` saves the visits and invoices changed since 18:00 on the previous working day, then copies the files to S3 and the volume | The job fails on PROD; no file for that day          |
| Bronze | 18:30, Monday to Friday | Loads that day's files from the volume as text; a re-run replaces only that day (`replaceWhere`)                                                | `bronze_files_present` or `bronze_rows_loaded` fails |
| Silver | After bronze            | Cleans the rows and MERGEs them on the visit id and invoice id, keeping the newest `updated_at`                                                 | An `error` rule fails and gold does not run          |
| Gold   | After silver            | Rebuilds the daily and hourly report for every day the run touched, plus the run date                                                           | A gold rule fails                                    |
| Alert  | When any step fails     | One failure email from Databricks to the bundle owner                                                                                           | -                                                    |

Raw files are never changed or deleted, so every table can be built again from them. Silver keeps one row per id, so loading the same rows twice never adds a row.

The job runs on serverless compute with `max_retries: 0` and `disable_auto_optimization: true`, so a failed step runs once and sends one email. On 25 December (the `holiday` parameter) the job skips the three steps.

## 3. Check a day

1. Are the raw files there? On the laptop:

   ```bash
   databricks fs ls dbfs:/Volumes/workspace/garighor/raw/visits/ -p garighor
   databricks fs ls dbfs:/Volumes/workspace/garighor/raw/invoices/ -p garighor
   ```

   You should see a `date=YYYY-MM-DD` folder for each working day. The same files are in `s3://trainee-30243-garighor-s3-data-raw/`. The `visits/date=2026-12-04` folder is test data from the Week 1 data test (#659207); it has no invoices and is never loaded.

2. Did the job pass? In Databricks open **Jobs & Pipelines**, then `garighor-daily-report`, then **Runs**. Each run shows `working_day`, `bronze`, `silver` and `gold`.

3. Which rules failed? In the SQL Editor:

   ```sql
   SELECT run_date, layer, rule, severity, failed_rows, passed, checked_at
   FROM workspace.garighor.dq_check_results
   WHERE run_date = DATE'2026-12-21'
   ORDER BY checked_at DESC, layer, rule
   ```

## 4. Re-run a day

Re-run a day when its run failed and the cause is fixed, or to show that a re-run is safe. In `data/databricks`:

```bash
databricks bundle run daily_report --params run_date=2026-12-21
```

You should see `TERMINATED SUCCESS`. Bronze replaces only that day, silver updates the same ids, and gold rebuilds only the days the files touch, so the numbers stay the same and nothing is counted twice. An empty `run_date` means today.

## 5. Backfill missed days

Run each missed day, **oldest first**, one after the other. Gold for a day is built from all of silver, so a later day's files (for example a car that left on the next day) can still change an earlier day; running in date order gives the final numbers.

```bash
databricks bundle run daily_report --params run_date=2026-12-17 && databricks bundle run daily_report --params run_date=2026-12-18
```

`&&` stops at the first failed day. Do not backfill Saturdays, Sundays or holidays: there is no export on those days, so bronze fails at `bronze_files_present`.

## 6. Fix a failed day

| What the email or run shows                                  | Cause                                                                        | What to do                                                                                                                                                                                                                                                                                                              |
| ------------------------------------------------------------ | ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| bronze: `bronze_files_present` failed                        | No file in the volume for that day: the server was off, or the export failed | Check S3 and the volume (section 3). If the file is in S3 only, the upload failed (often an expired Databricks token): renew the token (spec section 13), copy the file to the volume as shown below, then re-run the day. If there is no file at all, run the export by hand on PROD the same day, then re-run the day |
| bronze: `bronze_rows_loaded` failed                          | A file was not fully read                                                    | Open the file in the volume, check it is a complete CSV, then re-run the day                                                                                                                                                                                                                                            |
| silver: an `error` rule failed                               | A row has a missing or impossible value, or an id appears twice              | Read the rule and its description in `dq_check_results`. The raw file is never changed, so a re-run of that day fails again. Fix the cause in the application; the next export brings the corrected row, silver replaces it by id, and gold rebuilds the days it touches                                                |
| gold: an `error` rule failed                                 | The daily and hourly totals or the invoice amounts do not agree              | Read the failed rule; if the notebook is wrong, fix it in a pull request, run `databricks bundle deploy`, then re-run the day                                                                                                                                                                                           |
| A `warn` rule (`visits_not_empty`, `visits_parked_over_24h`) | A day without visits, or a car still parked after 24 hours                   | Nothing to fix; the run passes and the warning is kept in `dq_check_results`                                                                                                                                                                                                                                            |

**Run the export by hand** on PROD, as root in an SSM session, on the same day and before the server stops at 19:00:

```bash
kubectl delete job export-manual -n garighor --ignore-not-found && kubectl create job export-manual --from=cronjob/export -n garighor
kubectl logs -n garighor job/export-manual --all-containers -f
```

The export always takes the rows changed since 18:00 on the previous working day, counted from the day it runs. Run on a later day, it would miss the failed day's rows, so run it on the day itself. Rows that land in two files are kept once in silver. Then re-run the day (section 4).

**Copy a file from S3 to the volume** on the laptop, keeping its name (example for 21 December at 18:00):

```bash
aws s3 cp s3://trainee-30243-garighor-s3-data-raw/visits/date=2026-12-21/visits-1800.csv . --profile garighor && databricks fs cp visits-1800.csv dbfs:/Volumes/workspace/garighor/raw/visits/date=2026-12-21/visits-1800.csv -p garighor && rm visits-1800.csv
```

## 7. Rebuild bronze, silver and gold from raw

Use this when the tables are lost, damaged, or after a change to the notebooks. `dq_check_results` is kept as history.

1. In the SQL Editor, drop the six tables:

   ```sql
   DROP TABLE IF EXISTS workspace.garighor.bronze_visits;
   DROP TABLE IF EXISTS workspace.garighor.bronze_invoices;
   DROP TABLE IF EXISTS workspace.garighor.silver_visits;
   DROP TABLE IF EXISTS workspace.garighor.silver_invoices;
   DROP TABLE IF EXISTS workspace.garighor.gold_daily_summary;
   DROP TABLE IF EXISTS workspace.garighor.gold_hourly;
   SHOW TABLES IN workspace.garighor;
   ```

   Only `dq_check_results` is left. A dropped table can be brought back with `UNDROP TABLE` within 7 days.

2. Run every export day, oldest first, as in section 5 (17, 18 and 21 December on 22 December). The first run creates the tables again.

3. Compare the numbers with the ones taken before:

   ```sql
   SELECT 'daily' AS t, report_date, entries, exits, invoices, revenue_bdt, peak_cars_parked
   FROM workspace.garighor.gold_daily_summary
   UNION ALL SELECT 'silver_visits', NULL, COUNT(*), NULL, NULL, NULL, NULL FROM workspace.garighor.silver_visits
   UNION ALL SELECT 'silver_invoices', NULL, COUNT(*), NULL, NULL, NULL, NULL FROM workspace.garighor.silver_invoices
   UNION ALL SELECT 'gold_hourly', NULL, COUNT(*), NULL, NULL, NULL, NULL FROM workspace.garighor.gold_hourly
   ORDER BY t, report_date
   ```

Do not run the rebuild between 18:00 and 18:45, while the export and the scheduled job run.

## 8. Tests on 22 December 2026

| Test             | What was done                                                                              | Result                                                                                                                                             |
| ---------------- | ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Numbers before   | Snapshot of gold and silver at 4:49 PM                                                     | 17 Dec 17/4/4 (entries/exits/invoices), 18 Dec 0/0/0, 21 Dec 332/332/332, peak 13 each day; silver 349 visits, 336 invoices; `gold_hourly` 72 rows |
| Re-run           | 21 December run again at 4:58 PM                                                           | Success; bronze loaded 332 and 332 rows again; silver still 349 and 336; all numbers the same                                                      |
| Failed check     | 20 December (a Sunday, no export) run at 5:07 PM                                           | bronze failed at `bronze_files_present` (2 files missing), silver and gold skipped, one attempt only (bronze 24 s), one failure email              |
| Rebuild from raw | Six tables dropped at 5:15 PM; 17, 18 and 21 December run in order from 5:16 PM to 5:26 PM | All three runs succeeded; the same numbers as before, 72 hourly rows                                                                               |

Before this change, serverless auto-optimization retried a failed step once more: in the failed run of 18 December the failed step ran twice. `disable_auto_optimization: true` on each step stopped that (#659231).
