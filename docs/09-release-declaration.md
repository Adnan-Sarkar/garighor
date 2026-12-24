# Release Declaration

| Item    | Value                        |
| ------- | ---------------------------- |
| Project | GariGhor                     |
| Version | 1.0                          |
| Date    | 24 December 2026             |
| Author  | Adnan Sarkar (trainee-30243) |
| Redmine | #659243                      |
| Changes | **1.0:** First version       |
| Status  | Final release                |

This document states what is in PROD at the final freeze, the measured results and the known issues.

## 1. Release

| Item            | Value                                                                                                                 |
| --------------- | --------------------------------------------------------------------------------------------------------------------- |
| Release tag     | `v1.0.0` on `main`                                                                                                    |
| Release in PROD | The commit tagged `v1.0.0`                                                                                            |
| Helm chart      | `garighor` 0.4.17                                                                                                     |
| Deployed by     | GitHub Actions, workflow Promote to PROD. The run, its time and its result are in the Release Log on the Redmine wiki |
| Smoke check     | Part of every Promote run; a failed check rolls PROD back                                                             |
| DEV             | The same commit and the same image digests; a release must pass DEV before it can go to PROD                          |

## 2. What is in PROD

| Part                                    | Version         | Image digest                                                              |
| --------------------------------------- | --------------- | ------------------------------------------------------------------------- |
| users-api                               | Node.js 24.24.0 | `sha256:365714db1ba633c9b7c3da936c0fd8af697131218564c42d9677868d88c5d845` |
| spaces-api                              | Node.js 24.24.0 | `sha256:0619040b0d5b2c89f11c88b22f76baed2630c4653d6bf3c442e44e2cfc15d849` |
| sessions-api                            | Python 3.12.16  | `sha256:8179d707a3b20e7468e504bb358cdf9aff060750201a2f0db0c500c97bce2c25` |
| billing-api                             | Python 3.12.16  | `sha256:32ea9df8100575b928794f4923f7e634d4caa451adad8ecd2b415d493e6b79c6` |
| notifier-worker                         | Python 3.12.16  | `sha256:f05463c306a717f4e1d43efce0c88d4badd1eaff8bda5aca6d81fde63f94fb0b` |
| web                                     | nginx 1.30.9    | `sha256:cad76386dfa7b7278b58c7a885f980b00f6952e1f1cad81b33e68d12846bf326` |
| PostgreSQL, our image                   | 18.7            | `sha256:621b5ce95d910d9dd899c653b355a2ad03d0147271cb1685c605fe085e9ca5e0` |
| Redis, our image                        | 8.10.5          | `sha256:bed53a0af09ac5545cd50dc10b44335eb36dd7e1218fdb19a2b25f5f0ff5a492` |
| Mailpit, our image                      | 1.35.1          | `sha256:3179a44eaf6619e5cc1e46ac6b8507132124bd125558829b14a12ef4b676c9b7` |
| Grafana, our image                      | 13.4.0          | `sha256:d6b10a406c265e5315e9cab812d0a1f678e895a1b81215014472c718ceb44563` |
| Prometheus                              | 3.17.0          | `sha256:a6f2ddb4d32d78318cb4b13444db5bc15121785be19b74599ae1067a9a20761c` |
| Alertmanager                            | 0.35.1          | `sha256:4e3d029e69c7f61dd53a2b31a3dc427a2b81736cffca185c0854075e07969e36` |
| AWS for Fluent Bit                      | 3.5.13          | `sha256:c88c37c025bbb1a4aaffe31f79a3c5480ce6eb751907e5edb6907263a3912739` |
| AWS CLI, for the backup and export jobs | 2.44.7          | `sha256:fb403a66a6ff9d8b166a20c18e6904b04aa25fcf8f27ce748752dcffece394f7` |

| Platform      | Value                                                                        |
| ------------- | ---------------------------------------------------------------------------- |
| Server        | One EC2 t3a.medium, `i-0d34d4ca261e07c5d`, 30 GB gp3 disk, region ap-south-1 |
| System        | Ubuntu 24.04, k3s v1.37.3+k3s1                                               |
| AWS resources | Terraform folders `bootstrap`, `storage` and `platform`                      |
| Daily report  | Databricks job `garighor-daily-report`, deployed from `data/databricks`      |

## 3. Measured results

| Measure                                       | Goal                                                        | Result                                                                                                 |
| --------------------------------------------- | ----------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Service level                                 | 99.5% of check-ins and check-outs succeed in under 1 second | 100% in one test run: 927 requests on 21 December, 12:05 to 12:40 PM (#663917)                         |
| Uptime in working hours, checked from outside | Not set                                                     | 98.5% from 21 to 23 December; 84.1% from 17 to 23 December, because of Incident #663699 on 18 December |
| Recovery time, server lost                    | Under 30 minutes                                            | 7 min 57 s on 22 December (#664293); about 12 minutes on 23 December, with only the runbook (#659236)  |
| Data loss, server lost                        | At most 1 hour                                              | 7 min 45 s on 22 December, 742 of 742 rows restored; worst case 1 hour                                 |
| Bad release                                   | Rolled back by itself                                       | Drill passed on 22 December: the site was down for about 1 min 10 s (#664291)                          |
| Server reboot                                 | Not set                                                     | 1 min 18 s, by itself (#659227)                                                                        |
| Cost                                          | About 12 to 15 USD per month                                | 3.78 USD, read on 24 December at 8:54 AM; about 4.9 USD expected up to the handover                    |

The uptime check is part of the platform, so the minutes of a full rebuild are not measured. Details are in the [Recovery Plan and Test Report](07-recovery.md), the [Operations Runbook](06-runbook.md) and the [Cost Report](08-cost-report.md).

## 4. Known issues

| Issue                                                                                        | Effect                                                                                    | What to do                                                                                            |
| -------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Browsers warn about the certificate                                                          | PROD has no domain name, so the certificate is our own (ADR 0018)                         | Accept the warning; with a domain, use a public certificate                                           |
| A disabled caretaker can keep working for up to 12 hours                                     | The login stays valid until it expires; the application code is frozen since Checkpoint 1 | In an emergency, change the JWT secret, which signs everyone out; fix in the next application version |
| Failed sign-ins are not limited                                                              | Passwords can be tried without a limit                                                    | The owner password is long and generated; add a limit in the next application version                 |
| Prometheus, Alertmanager and Grafana have known HIGH vulnerabilities without a fixed release | Low: none of them is open to the internet (ADR 0011)                                      | Update when fixed releases are out                                                                    |
| An image that does not change is not scanned again by the pipeline                           | New vulnerabilities are found only by a scan by hand (runbook, section 11.4)              | Add a weekly scan                                                                                     |
| A failed backup sends no alert                                                               | It is seen only in the daily check (runbook, section 6.4)                                 | Add kube-state-metrics and an alert rule for failed jobs                                              |
| Logs of the backup and export jobs are not sent to CloudWatch                                | They can be read only in the cluster, until the job is removed                            | Add a log group for the jobs                                                                          |
| One server, and its public IP changes at every start                                         | A lost server means a rebuild of about 8 to 12 minutes                                    | Accepted: limits of the AWS guideline                                                                 |
| The first Promote after a Restore PROD run restarts every pod                                | The site can be down for a short time while PostgreSQL restarts                           | Run it in a quiet time; later releases restart only the changed parts                                 |
| Restore PROD does not check a release tag that is typed by hand                              | A release that did not pass DEV could be restored                                         | Leave the field empty; the workflow then takes the newest tested release                              |
| Password rotation is documented but not rehearsed                                            | Rotation needs a planned maintenance window (runbook, section 11.7)                       | Rehearse the rotation on DEV, then schedule it for PROD                                               |
| Setup in a new AWS account is documented but not tested                                      | The first setup may take longer than a normal rebuild (runbook, section 5.3)              | Run a trial setup in the new account before the move                                                  |
