# Cost Report

| Item    | Value                                                                                                                                                                           |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Project | GariGhor                                                                                                                                                                        |
| Version | 1.2                                                                                                                                                                             |
| Date    | 24 December 2026                                                                                                                                                                |
| Author  | Adnan Sarkar (trainee-30243)                                                                                                                                                    |
| Redmine | #659168, #659223, #663744, #659233, #659235, #659243                                                                                                                            |
| Changes | **1.0:** first version, with the cost from Cost Explorer up to 22 December<br>**1.1:** Cost of 23 December and CPU credit cost added<br>**1.2:** Cost read again on 24 December |
| Status  | For client review                                                                                                                                                               |

## Contents

| Section                                                  | What it covers                              |
| -------------------------------------------------------- | ------------------------------------------- |
| [1. Summary](#1-summary)                                 | What the project cost and what it will cost |
| [2. Cost by service](#2-cost-by-service)                 | Cost Explorer figures, read on 24 December  |
| [3. CPU credits](#3-cpu-credits)                         | The cost of unlimited mode                  |
| [4. Cost over time](#4-cost-over-time)                   | The cost checks so far                      |
| [5. Expected total](#5-expected-total)                   | Estimate up to the handover                 |
| [6. What keeps the cost low](#6-what-keeps-the-cost-low) | The controls in place                       |
| [7. How to check the cost](#7-how-to-check-the-cost)     | The command, and what it does not show      |

## 1. Summary

| Measure                                  | Value                                                                                                  |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Cost in December 2026 so far             | **3.78 USD** (Cost Explorer, read on 24 December at 8:54 AM, resources tagged `Owner = trainee-30243`) |
| Estimated cost for December, to handover | About 4.9 USD tagged, plus about 0.60 USD for the untagged public IPv4 address (section 7)             |
| Estimate in the project plan             | 12 to 15 USD per month                                                                                 |
| CPU credits charged (unlimited mode)     | 0.05 USD, on 22 December (section 3)                                                                   |
| Paid services outside AWS                | None: Databricks Free Edition and GitHub Actions cost nothing                                          |

The cost is well below the plan's estimate, because the server runs only on working days from 09:00 to 19:00 and every other service is used in very small amounts.

## 2. Cost by service

Cost Explorer, unblended cost from 1 December 2026, read at 8:54 AM on 24 December. Cost Explorer is about one day behind, so only the first part of 23 December is in these figures.

| Service                  | Cost (USD) | What it is                                                                                                                                                   |
| ------------------------ | ---------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| EC2 compute              |     2.3518 | The t3a.medium server (`BoxUsage:t3a.medium`), about 96 running hours (2.3518 / 0.0246 USD per hour)                                                         |
| EC2 other                |     1.3939 | The 30 GB gp3 disk (`EBS:VolumeUsage.gp3`, 1.3457), billed also when the server is stopped; CPU credits (`CPUCredits:t3a`, 0.0468); data transfer under 0.01 |
| ECR                      |     0.0344 | Image storage (`TimedStorage-ByteHrs`); old images are removed by the lifecycle rule                                                                         |
| S3                       |     0.0044 | Requests for backups, raw data and Terraform state                                                                                                           |
| CloudWatch               |     0.0001 | Logs kept 7 days, alarms                                                                                                                                     |
| Lambda, SNS, EventBridge |     0.0000 | Within the free tier                                                                                                                                         |
| **Total**                |   **3.78** |                                                                                                                                                              |

The disk is about 36% of the cost. It is billed every hour, also at night, at weekends and on holidays, until the server is destroyed at handover.

## 3. CPU credits

The server runs in unlimited CPU mode since 18 December (ADR 0017, #663744). Extra CPU use above the earned credits is billed at 0.05 USD per vCPU-hour, which is 60 credits, and shows in Cost Explorer as the usage type `CPUCredits:t3a`.

Cost Explorer shows it for one day only: **0.047 USD** on 22 December, a day with several releases, two server rebuilds and the failure tests. Three servers ran that day, one after the other, and `CPUSurplusCreditsCharged` in CloudWatch gives the same amount:

| Server on 22 December                         | Credits charged | Cost (USD) |
| --------------------------------------------- | --------------: | ---------: |
| First server, replaced in the first rebuild   |            22.8 |      0.019 |
| Second server, replaced in the second rebuild |             3.4 |      0.003 |
| Third server                                  |            30.0 |      0.025 |
| **Total**                                     |        **56.2** |  **0.047** |

The CloudWatch alarm `cpu-credits-charged` sent its email at 19:07, just after the 19:00 stop, as planned. On 21 December CloudWatch also counted 10.9 credits (less than 0.01 USD), but Cost Explorer shows no cost for that day.

## 4. Cost over time

| Cost check  | Period           | Cost (USD) | Redmine |
| ----------- | ---------------- | ---------: | ------- |
| 18 December | 1 to 15 December |       1.56 | #659223 |
| 18 December | 1 to 18 December |       2.32 | #659223 |
| 22 December | 1 to 22 December |       3.19 | #659233 |
| 23 December | 1 to 23 December |       3.58 | #659235 |
| 24 December | 1 to 24 December |       3.78 | #659243 |

The cost grows by about 0.35 USD on a full working day (server and disk) and by about 0.09 USD (the disk only) on a day the server is off.

## 5. Expected total

| Period                              | Basis                                                          |    Cost (USD) |
| ----------------------------------- | -------------------------------------------------------------- | ------------: |
| Up to the first part of 23 December | Cost Explorer, read on 24 December                             |          3.78 |
| Rest of 23 December                 | About 4 server hours (0.10) and the disk (0.04)                |          0.14 |
| 24 and 28 December                  | 2 working days, about 10 server hours each (0.25) and the disk |          0.68 |
| 25 to 27 December                   | Server off, disk only                                          |          0.27 |
| **Total to handover**               |                                                                | **About 4.9** |

All resources are destroyed on 28 December, after the presentation, so nothing is billed after that. If the presentation needs extra server hours, each hour adds about 0.025 USD.

## 6. What keeps the cost low

- One t3a.medium server in ap-south-1, the cheapest allowed region (ADR 0014); no NAT gateway, load balancer, Elastic IP or managed database.
- EventBridge Scheduler stops the server at 19:00 and starts it at 09:00 on working days; it stays off at weekends, does not start on 25 December, and was stopped again at 09:15 on the 16 December holiday (ADR 0010).
- Logs are kept 7 days; old ECR images are removed by a lifecycle rule; old S3 object versions expire after 30 days.
- The daily report runs on Databricks Free Edition; CI/CD runs on GitHub Actions and on the DEV VM runner, with no charge.
- Cost Explorer is checked twice a week and recorded in Redmine.

## 7. How to check the cost

On the laptop, in Git Bash (Cost Explorer is a global service, so the region is `us-east-1`; set `End` to tomorrow):

```bash
aws ce get-cost-and-usage \
  --profile garighor \
  --region us-east-1 \
  --time-period Start=2026-12-01,End=2026-12-25 \
  --granularity MONTHLY \
  --metrics UnblendedCost \
  --group-by Type=DIMENSION,Key=SERVICE \
  --filter '{"Tags": {"Key": "Owner", "Values": ["trainee-30243"]}}' \
  --query "ResultsByTime[0].Groups[].[Keys[0], Metrics.UnblendedCost.Amount]" \
  --output table
```

Use `Key=USAGE_TYPE` instead of `Key=SERVICE` to see the disk, data transfer and CPU credits lines. The console tag filter is not allowed for trainees, so the command line is used.

The tag filter shows only costs that carry the `Owner` tag. Charges that AWS does not tag, such as the public IPv4 address of the server (0.005 USD per hour while it runs, an estimated 0.48 USD up to this reading and 0.60 USD up to the handover), are not in this view.
