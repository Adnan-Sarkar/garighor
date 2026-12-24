# Recovery Plan and Test Report

| Item    | Value                                                                                                                                                                                                                                                                                                                                          |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Project | GariGhor                                                                                                                                                                                                                                                                                                                                       |
| Version | 1.4                                                                                                                                                                                                                                                                                                                                            |
| Date    | 24 December 2026                                                                                                                                                                                                                                                                                                                               |
| Author  | Adnan Sarkar (trainee-30243)                                                                                                                                                                                                                                                                                                                   |
| Redmine | #662419, #659226, #664291, #664293, #663921, #659227, #663919, #659235, #659236, #659243                                                                                                                                                                                                                                                       |
| Changes | **1.0:** first version; recovery procedure and drill history moved here from section 11 of the technical specification<br>**1.1:** the site check uses HTTPS (ADR 0018)<br>**1.2:** Alert email confirmation and daily report tests added<br>**1.3:** Rebuild of 23 December added<br>**1.4:** Limits updated after the rebuild of 23 December |
| Status  | For client review                                                                                                                                                                                                                                                                                                                              |

## Contents

| Section                                                                                | What it covers                                            |
| -------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| [1. Purpose](#1-purpose)                                                               | What this document is for                                 |
| [2. Targets and results](#2-targets-and-results)                                       | Recovery time and data loss, target and measured          |
| [3. Failures and what happens](#3-failures-and-what-happens)                           | Each kind of failure, how it recovers, time and data loss |
| [4. Failure tests on 22 December 2026](#4-failure-tests-on-22-december-2026)           | Parts broken on purpose on PROD and what happened         |
| [5. Restore drills](#5-restore-drills)                                                 | Every full rebuild and restore so far                     |
| [6. Full recovery procedure](#6-full-recovery-procedure)                               | How to rebuild PROD and restore the data                  |
| [7. Limits](#7-limits)                                                                 | What recovery does not cover                              |
| [8. Daily report tests on 22 December 2026](#8-daily-report-tests-on-22-december-2026) | Re-run, failed check and rebuild from raw                 |

## 1. Purpose

This document says how PROD recovers when something breaks, which failures were rehearsed, how long recovery took (RTO) and how much data could be lost (RPO). The design is in section 11 of the technical specification. Day-to-day operation is in the Operations Runbook (`docs/06-runbook.md`).

All times are Asia/Dhaka unless marked UTC.

## 2. Targets and results

| Measure                               | Target           | Measured                                                                                                       |
| ------------------------------------- | ---------------- | -------------------------------------------------------------------------------------------------------------- |
| Recovery time (RTO), full server loss | Under 30 minutes | 7 min 57 s: old server terminated 12:07:45 PM, site back 12:15:42 PM on 22 December (#664293)                  |
| Data loss (RPO), full server loss     | Within 1 hour    | 7 min 45 s: last backup 12:00 PM, server terminated 12:07:45 PM. Worst case 1 hour, because backups are hourly |
| Recovery time, server reboot          | Not set          | 1 min 18 s, by itself                                                                                          |
| Recovery time, one service down       | Not set          | About 11 s, by itself                                                                                          |
| Data loss, pod, database or reboot    | None             | None: 742 of 742 rows and 380/367 visits/invoices kept                                                         |

## 3. Failures and what happens

| Failure                     | How it recovers                                                                                                                          | Users see                                                                  | Time                          | Data loss                                                 |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- | ----------------------------- | --------------------------------------------------------- |
| One pod of a service stops  | Kubernetes starts a new pod; the second copy keeps serving                                                                               | Nothing                                                                    | New pod Ready in 11 s         | None                                                      |
| Both pods of a service stop | Kubernetes starts new pods                                                                                                               | Errors on that part only (503); the web page stays up                      | About 11 s                    | None; a gate request in that window fails and is repeated |
| PostgreSQL pod stops        | Kubernetes starts it again on the same disk                                                                                              | Nothing in the test; a request needing the database in those seconds fails | Ready in 6 s                  | None                                                      |
| Traefik restarts            | Kubernetes starts it again                                                                                                               | No answer                                                                  | About 9 s                     | None                                                      |
| Server reboot               | k3s and every pod start by themselves                                                                                                    | No answer, then 503 for a few seconds                                      | 1 min 18 s                    | None                                                      |
| Bad release                 | The Promote workflow rolls back by itself when the smoke check fails (#664291)                                                           | 404 errors                                                                 | About 1 min 10 s in the drill | None                                                      |
| Server or platform lost     | Terraform rebuilds the platform; Restore PROD deploys and restores the newest backup                                                     | Site down                                                                  | 7 min 57 s                    | Changes since the last hourly backup                      |
| Image pull login expires    | The kubelet ECR credential provider gets a new login on every pull (#663918); this caused Incident #663699 on 18 December before the fix | Nothing                                                                    | Not needed                    | None                                                      |

What the answer code means during a failure:

- **No answer** (`000`): nothing listens on port 443; Traefik or the server is starting.
- **503**: Traefik has the route, but no pod behind it is ready. k3s runs Traefik with `allowEmptyServices=true`, so routes stay while pods restart.
- **404 on every path**: Traefik has no Ingress loaded, for example on a fresh server before Helm creates it (#663921).

## 4. Failure tests on 22 December 2026

Each test ran on PROD (`i-07be8e3d136b93227`) with a 1-second check of the web page and of the spaces API from the laptop. Without a login, the spaces API answers 401, which means it is up.

| Test                     | Time       | What was done                                                    | What happened                                                                                                                                                 | Result                                   |
| ------------------------ | ---------- | ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| 1a. One app pod killed   | 2:53:19 PM | One of the two `spaces-api` pods deleted                         | New pod Ready in 11 s; every check was `web 200 spaces 401`                                                                                                   | Passed, no errors                        |
| 1b. Whole service killed | 2:56:00 PM | Both `spaces-api` pods deleted                                   | Spaces API answered 502, no answer, then 503 until about 2:56:09 PM; web page 200 the whole time; new pods Ready in 12 s                                      | Passed, about 11 s of errors on one part |
| 2. Database killed       | 3:02:10 PM | `postgres-0` deleted                                             | Ready again in 6 s; no error in the checks; 742 of 742 rows; 3-car gate simulator passed afterwards                                                           | Passed, no data lost                     |
| 3. Server reboot         | 3:07:32 PM | `reboot` on the server                                           | No answer from 3:07:30 PM; web 200 at 3:08:45 PM, spaces API 401 at 3:08:48 PM; node Ready, all 19 pods Running; visits 380 and invoices 367 before and after | Passed, 1 min 18 s down                  |
| Traefik restart          | 2:29:07 PM | Traefik pod deleted (#663921)                                    | No answer from 2:29:11 to 2:29:17 PM, then 200; no 404                                                                                                        | Passed, about 9 s down                   |
| Bad release              | 9:09 AM    | Release with a wrong ingress class promoted on purpose (#664291) | Smoke check failed and Helm rolled back by itself; site down from 9:09:19 to 9:10:30 AM                                                                       | Passed, about 1 min 10 s down            |

## 5. Restore drills

| Date                 | Ticket  | Backup used                                   | Result                                                                                                                                     | Recovery time                                               | Data                                                    |
| -------------------- | ------- | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------- | ------------------------------------------------------- |
| 14 December, drill 1 | #662419 | Final backup of 14 December                   | Databases restored in 19 s, but the apps failed to start together at 0 CPU credits; started by hand one by one                             | 1 h 4 min 48 s                                              | 53 of 53 rows                                           |
| 14 December, drill 2 | #662419 | `postgres/2026-12-14/1057`                    | Workflow fixed to start the apps one by one; the first new server did not register with Systems Manager, so the platform was rebuilt again | 1 h 12 min 5 s                                              | 55 of 55 rows                                           |
| 21 December          | #659226 | Named by hand                                 | Restore PROD with the default image tag                                                                                                    | 4 min 43 s                                                  | 742 of 742 rows; RPO about 8 min                        |
| 22 December, drill 1 | #664293 | `postgres/2026-12-22/0500` (picked by itself) | Two problems found and fixed (below); restore then succeeded in 5 min 52 s                                                                 | Not measured as a clean run                                 | 742 of 742 rows                                         |
| 22 December, drill 2 | #664293 | `postgres/2026-12-22/0600` (picked by itself) | Clean run with every input empty                                                                                                           | 7 min 57 s                                                  | 742 of 742 rows; RPO 7 min 45 s                         |
| 23 December          | #659236 | `postgres/2026-12-23/1200` (picked by itself) | Rebuilt only with the steps of the runbook; 29 resources destroyed and created, restore run 6 min 14 s                                     | About 12 min from the start of the destroy, 6:08 to 6:20 PM | 380 of 380 visits, 367 of 367 invoices; RPO about 8 min |

Problems found in the 22 December drill 1, both fixed before drill 2:

- Restore PROD was denied when listing the backup folders, because the storage change that allows it had not been applied yet. Lesson: apply a Terraform change before relying on it (PR #65 applied).
- The rebuild re-created the one-time holiday stop for 16 December. A one-time schedule with a past date runs at once, so it stopped the new server 53 s after launch. The platform now creates holiday stops only for dates still ahead (PR #66).

The 14 December drills ran in standard CPU credit mode. Since 18 December the server runs in unlimited mode (ADR 0017), and the drills since then had no startup problems.

## 6. Full recovery procedure

**When to use it:** the PROD server is gone, or it is broken and a reboot does not help. A normal release still goes through Promote to PROD; Restore PROD is only for a new, empty server. It takes 10 to 15 minutes.

**Where:** steps 1 to 3 and 5 run in Git Bash on the laptop with the AWS profile `garighor`; step 4 runs in GitHub.

### Step 1. Check the last backup

```bash
aws s3 ls s3://trainee-30243-garighor-s3-backup/postgres/ \
  --recursive \
  --profile garighor \
  | tail --lines 4
```

You should see four files in the newest folder (UTC time), for example `postgres/2026-12-22/0600/users_db.dump`, `spaces_db.dump`, `sessions_db.dump` and `billing_db.dump`. Data written after this backup is lost.

### Step 2. Rebuild the server

```bash
export AWS_PROFILE=garighor
cd ~/projects/garighor/infra/terraform/platform
terraform destroy
```

Type `yes`. You should see `Destroy complete! Resources: 29 destroyed.`

```bash
terraform apply
```

Type `yes`. You should see `Apply complete! Resources: 29 added` and the new `app_instance_id` and `app_public_ip`. Only the platform layer is rebuilt; backups, images and secrets are in the storage layer and stay.

### Step 3. Check the new server

```bash
aws ec2 describe-instances \
  --profile garighor \
  --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
  --query "Reservations[].Instances[].[InstanceId, PublicIpAddress, State.Name]" \
  --output table
```

You should see the new server as `running` with its IP address. The old server is shown as `terminated`. Wait about 2 minutes for k3s to start.

### Step 4. Run Restore PROD

In GitHub: **Actions > Restore PROD > Run workflow**, branch `main`. Leave the image tag and the backup folder empty and type `RESTORE-PROD`. Empty fields mean: the newest release that passed CI and DEV, and the newest complete backup.

You should see `Using backup folder: postgres/...` near the start and `Restore completed successfully: postgres/...` at the end, about 6 minutes later.

### Step 5. Check the site

```bash
IP=$(aws ec2 describe-instances \
  --profile garighor \
  --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
            "Name=instance-state-name,Values=running,stopped" \
  --query "Reservations[].Instances[].PublicIpAddress" \
  --output text | tr --delete '\r')

echo $IP
curl --insecure --head https://$IP/
```

The first line should show `200`. `--insecure` is needed because the certificate is our own. The hourly backup starts again at the next full hour.

Then open the email "AWS Notification - Subscription Confirmation" and confirm it. The rebuild makes a new alert subscription, and no alert email arrives until it is confirmed.

### If something goes wrong

| Problem                                                           | What to do                                                                                                               |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Restore PROD says the server already has the `garighor` namespace | The server is not new. Never restore over a running PROD; rebuild it (step 2)                                            |
| The new server shows `stopped`                                    | Check the scheduler for a stop schedule with a past date, start the server, then continue                                |
| Restore PROD fails half way                                       | Read the workflow log, rebuild the server (step 2) and run Restore PROD again. Do not run Promote to PROD on that server |
| The server does not appear in Systems Manager                     | Check its status checks, boot log and instance profile before rebuilding again                                           |

## 7. Limits

- Restore runs only on a fresh, empty server, never on a running PROD.
- Data written after the last hourly backup is lost when the server is lost. Backups do not run while the server is stopped, so the worst case during working hours is 1 hour.
- Redis starts empty after a rebuild, so a receipt email that was still waiting at the moment of failure may not be sent. The visit and invoice are kept.
- Old Mailpit messages are not restored.
- Each database is restored in one transaction, but the four databases are restored one after another.
- The Systems Manager registration failure of 14 December was not explained; it did not happen in the rebuilds of 21, 22 and 23 December.

## 8. Daily report tests on 22 December 2026

| Test             | What was done                                                                              | Result                                                                                                                                             |
| ---------------- | ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Numbers before   | Snapshot of gold and silver at 4:49 PM                                                     | 17 Dec 17/4/4 (entries/exits/invoices), 18 Dec 0/0/0, 21 Dec 332/332/332, peak 13 each day; silver 349 visits, 336 invoices; `gold_hourly` 72 rows |
| Re-run           | 21 December run again at 4:58 PM                                                           | Success; bronze loaded 332 and 332 rows again; silver still 349 and 336; all numbers the same                                                      |
| Failed check     | 20 December (a Sunday, no export) run at 5:07 PM                                           | bronze failed at `bronze_files_present` (2 files missing), silver and gold skipped, one attempt only (bronze 24 s), one failure email              |
| Rebuild from raw | Six tables dropped at 5:15 PM; 17, 18 and 21 December run in order from 5:16 PM to 5:26 PM | All three runs succeeded; the same numbers as before, 72 hourly rows                                                                               |

Before this change, serverless auto-optimization retried a failed step once more: in the failed run of 18 December the failed step ran twice. `disable_auto_optimization: true` on each step stopped that (#659231).

The steps to do this again are in section 9 of the [Operations Runbook](06-runbook.md#9-daily-report).
