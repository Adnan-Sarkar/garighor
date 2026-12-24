# Business Requirements Document (BRD)

| Item    | Value                                                                                                                                                       |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Project | GariGhor, parking management for a single site                                                                                                              |
| Version | 1.3                                                                                                                                                         |
| Date    | 24 December 2026                                                                                                                                            |
| Author  | Adnan Sarkar (trainee-30243)                                                                                                                                |
| Redmine | #659096, #660635, #659235, #659243                                                                                                                          |
| Changes | **1.1:** schedule constraints updated for the final freeze on 24 Dec<br>**1.2:** Approved targets and measured cost added<br>**1.3:** Measured cost updated |
| Status  | For client review                                                                                                                                           |

## Contents

| Section                                                            | What it covers                                           |
| ------------------------------------------------------------------ | -------------------------------------------------------- |
| [1. Purpose](#1-purpose)                                           | Why this document exists                                 |
| [2. Background](#2-background)                                     | The problem GariGhor solves                              |
| [3. Business objectives](#3-business-objectives)                   | What success looks like for the business                 |
| [4. Stakeholders and users](#4-stakeholders-and-users)             | Who is involved and who uses the system                  |
| [5. Scope](#5-scope)                                               | What is in and what is out                               |
| [6. Functional requirements](#6-functional-requirements)           | What the application must do                             |
| [7. Business rules](#7-business-rules)                             | Rules the system must always follow                      |
| [8. Daily business report](#8-daily-business-report)               | The figures the owner gets every day                     |
| [9. Platform requirements](#9-platform-requirements)               | How the platform must run, stay safe and stay affordable |
| [10. Assumptions and constraints](#10-assumptions-and-constraints) | What this plan relies on                                 |
| [11. Acceptance](#11-acceptance)                                   | How each requirement is proven                           |
| [12. Glossary](#12-glossary)                                       | Terms used in this document                              |

## 1. Purpose

This document describes what the parking site owner needs from GariGhor and what the client must see to accept the project. It is the starting point for the Work Breakdown Structure, the Project Plan and the Technical Specification.

## 2. Background

A small parking site today runs on paper slips and cash. The caretaker writes the plate on a slip at entry, works out the fee by hand at exit and keeps the cash in a box. At the end of the day the owner cannot tell:

- how many cars came in and how long they stayed
- how much money should be in the cash box
- when the site is busiest and how full it gets

Disputes about the fee are common, and a full site is only noticed when a driver is already at the gate.

GariGhor replaces the slip with a digital visit record, calculates the fee automatically, keeps a live count of free spaces and gives the owner a daily report.

## 3. Business objectives

Business objectives (BO) state what the business expects to gain from GariGhor.

| ID    | Objective                                                             | Measure                                                    |
| ----- | --------------------------------------------------------------------- | ---------------------------------------------------------- |
| BO-01 | Every car that enters and leaves is recorded                          | No visit without a check-in and check-out record           |
| BO-02 | The fee is always correct and the same for the same stay              | Fee comes only from the owner's tariff, never typed        |
| BO-03 | The owner knows how full the site is at any moment                    | Live free-space count on the dashboard                     |
| BO-04 | The owner sees revenue and occupancy for each day without manual work | Daily report produced automatically                        |
| BO-05 | The gate keeps working at peak times                                  | Check-in and check-out stay fast and reliable (see NFR-01) |
| BO-06 | Running costs stay low                                                | Monthly cloud cost known and kept low                      |

## 4. Stakeholders and users

### Application users

| User                   | Access            | How they use GariGhor                                                                              |
| ---------------------- | ----------------- | -------------------------------------------------------------------------------------------------- |
| Owner (admin)          | Full access       | Sets capacity and tariff, manages caretakers, follows live occupancy, revenue and the daily report |
| Caretaker (gate staff) | Gate access       | Checks cars in and out quickly, sees the fee and collects cash                                     |
| Driver                 | No account needed | Pays a fair, calculated fee and can receive a receipt by email                                     |

### Project stakeholders

| Stakeholder      | Interest                                                                                      |
| ---------------- | --------------------------------------------------------------------------------------------- |
| Client           | Approves the plan, reviews progress and evidence at each checkpoint, and accepts the platform |
| Engineering lead | Follows the code and its history in the repository                                            |
| DevOps engineer  | Plans, builds, operates and documents the platform                                            |

## 5. Scope

### In scope

- One parking site with a fixed number of spaces
- Owner and caretaker accounts with different permissions
- Check-in and check-out by number plate at the gate
- Automatic fee calculation from the owner's tariff, paid in cash at the gate
- Receipt email to the driver when an email is given
- Owner dashboard: live occupancy, today's revenue and visits, recent activity
- Daily business report built from the day's data
- DEV and PROD environments, release automation, monitoring, backups, security and cost control as required by the handbook

### Out of scope

- More than one site or multiple operators
- Driver accounts or a driver app
- Online payment, payment gateways or card readers
- Maps, GPS, space reservation or barrier hardware
- Number plate recognition by camera
- Any paid third-party service

## 6. Functional requirements

Functional requirements (FR) describe what the application must do. All functional requirements are **Must**: each one is needed for acceptance.

### Access

| ID    | Requirement                                                                 | Priority |
| ----- | --------------------------------------------------------------------------- | -------- |
| FR-01 | Owner and caretaker sign in with a username and password                    | Must     |
| FR-02 | Only the owner can change capacity and tariff and manage caretaker accounts | Must     |
| FR-03 | Every request without a valid sign-in is refused                            | Must     |
| FR-04 | The owner can create and manage caretaker accounts                          | Must     |

### Gate

| ID    | Requirement                                                                              | Priority |
| ----- | ---------------------------------------------------------------------------------------- | -------- |
| FR-05 | The caretaker checks a car in by plate, with an optional driver email                    | Must     |
| FR-06 | Check-in is refused when the site is full, with a clear message                          | Must     |
| FR-07 | A plate that is already inside cannot be checked in again                                | Must     |
| FR-08 | The caretaker checks a car out and sees the fee to collect                               | Must     |
| FR-09 | Check-out frees the space at once                                                        | Must     |
| FR-10 | If another part of the system is down, the gate shows a clear error and no space is lost | Must     |

### Billing and receipts

| ID    | Requirement                                                                       | Priority |
| ----- | --------------------------------------------------------------------------------- | -------- |
| FR-11 | The fee is calculated from the tariff and the length of stay (see BR-03 to BR-05) | Must     |
| FR-12 | Each visit has exactly one invoice, even if check-out is retried                  | Must     |
| FR-13 | A receipt email is sent after check-out when the driver gave an email             | Must     |
| FR-14 | Receipt emails never delay the gate; a failed email is retried later              | Must     |

### Owner dashboard

| ID    | Requirement                                                                     | Priority |
| ----- | ------------------------------------------------------------------------------- | -------- |
| FR-15 | The dashboard shows cars parked now, free spaces and today's revenue and visits | Must     |
| FR-16 | The dashboard shows entries by hour and recent activity for today               | Must     |
| FR-17 | Figures on the dashboard match the receipts (same rounding as billing)          | Must     |

## 7. Business rules

Business rules (BR) are conditions the system must always enforce.

| ID    | Rule                                                                                                   |
| ----- | ------------------------------------------------------------------------------------------------------ |
| BR-01 | A space is taken only if one is free. Two gates can never take the last space at the same time         |
| BR-02 | A plate can have only one open visit                                                                   |
| BR-03 | The fee depends only on the tariff set by the owner and the time between check-in and check-out        |
| BR-04 | A short stay within the owner's grace period is free                                                   |
| BR-05 | Stay time is rounded up to the next full billing unit                                                  |
| BR-06 | Payment is cash at the gate; the system records the amount, it does not take payment                   |
| BR-07 | If a check-in fails after a space was taken, that space is given back, so the free count stays correct |
| BR-08 | Money amounts are in Bangladeshi Taka (BDT) and the site time zone is Asia/Dhaka                       |
| BR-09 | The driver's email is used only for the receipt and is never shown in reports                          |

## 8. Daily business report

The owner gets one report per day, built automatically from that day's visits and invoices. Each report figure has an RP identifier.

| ID    | Figure           | Meaning                                               |
| ----- | ---------------- | ----------------------------------------------------- |
| RP-01 | Visits           | Number of cars that checked out that day              |
| RP-02 | Revenue          | Total fees for those visits, in BDT                   |
| RP-03 | Average stay     | Average time between check-in and check-out           |
| RP-04 | Occupancy rate   | How full the site was across the day, as a percentage |
| RP-05 | Peak entry hours | Number of check-ins in each hour of the day           |

Report rules:

- The report runs every working day without anyone starting it
- Raw daily data is kept unchanged, so any day can be rebuilt
- Running the same day again gives the same figures
- The data is checked before the report is updated: not empty, no duplicates, required fields present, sensible values and totals that match the source
- A failed run sends an alert email and leaves the previous report in place
- Plates are hashed and driver emails are removed before the data reaches the report

## 9. Platform requirements

Non-functional requirements (NFR) describe how well the platform must run, rather than what the application does. Each one maps to a must-have in the project handbook.

| ID     | Requirement                                                                                                              | Handbook must-have |
| ------ | ------------------------------------------------------------------------------------------------------------------------ | ------------------ |
| NFR-01 | Check-in and check-out succeed quickly and reliably during working hours, against a measured service level               | 5                  |
| NFR-02 | A DEV environment on a local machine and a PROD environment on AWS, both built only from code                            | 1, 2               |
| NFR-03 | Every part runs in containers on Kubernetes in both environments                                                         | 3                  |
| NFR-04 | A change reaches PROD automatically after tests, security checks and an approval step, as the same build that ran in DEV | 4                  |
| NFR-05 | A bad release can be rolled back without downtime                                                                        | 4                  |
| NFR-06 | The health of every part is visible, and an alert email is sent when something breaks                                    | 5                  |
| NFR-07 | Data is backed up, a restore is proven, and the recovery time and data loss are stated                                   | 6                  |
| NFR-08 | Failures are rehearsed (a part stops, the database stops, the server restarts)                                           | 6                  |
| NFR-09 | No secrets in code, least access for every role, and nothing public that need not be                                     | 7                  |
| NFR-10 | The daily report in section 8 runs automatically with checks, safe re-runs and failure alerts                            | 8                  |
| NFR-11 | The monthly cost is known and kept low; servers stop outside working hours                                               | 9                  |
| NFR-12 | Documents let another engineer run, fix and rebuild the platform                                                         | 10                 |

Targets approved at Checkpoint 1:

| Target               | Value                                                                                                                            |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Service level (SLO)  | 99.5% of check-ins and check-outs succeed in under 1 second, during working hours                                                |
| Recovery point (RPO) | At most 1 hour of data lost                                                                                                      |
| Recovery time (RTO)  | Service back in under 30 minutes                                                                                                 |
| Working hours        | Monday to Friday, 09:00 to 19:00 Asia/Dhaka                                                                                      |
| Monthly cost         | About 12 to 15 USD (estimate); measured: 3.78 USD in December, read on 24 December at 8:54 AM ([Cost Report](08-cost-report.md)) |

## 10. Assumptions and constraints

Assumptions:

- One parking site, which may have more than one gate; several caretakers can work at the same time, each on their own device
- Test traffic from the gate simulator stands in for real cars
- Receipts go to Mailpit, a local test inbox, because paid email services are not allowed

Constraints:

- Solo project of 19 working days, from 1 to 29 December 2026, with checkpoints on 4, 11, 18 and 24 December
- All work is finished by Checkpoint 4 and the final freeze on 24 December at 17:00; the presentation is on 28 December, followed the same day by the live clean-up of AWS, the reflection, and closing tickets and time logs
- One AWS region and one t3a.medium server with up to 30 GB of gp3 storage; no NAT gateway, Elastic IP or load balancer
- Every AWS resource named and tagged by the AWS guideline; every IAM role has the trainee permissions boundary
- The daily report is built in Databricks Free Edition, as the Data Engineering guideline requires
- No paid third-party services, domains or certificates
- Application code is frozen after Checkpoint 1, apart from fixes

## 11. Acceptance

| Requirements                     | How it is proven                                                                          | When         |
| -------------------------------- | ----------------------------------------------------------------------------------------- | ------------ |
| FR-01 to FR-17, BR-01 to BR-09   | Service tests, the end-to-end check and the gate simulator run locally                    | Checkpoint 1 |
| NFR-02, NFR-03                   | The app works in DEV and PROD, both rebuilt from code                                     | Checkpoint 2 |
| NFR-01, NFR-04 to NFR-06         | A change reaches PROD with approval, a rollback, dashboards and an alert                  | Checkpoint 3 |
| NFR-07 to NFR-12, RP-01 to RP-05 | Restore drill, chaos tests, security review, report runs, cost report, handover documents | Checkpoint 4 |

Evidence for each checkpoint is attached to its Redmine tickets and linked from the checkpoint evidence page.

## 12. Glossary

| Term          | Meaning                                                                                                                 |
| ------------- | ----------------------------------------------------------------------------------------------------------------------- |
| BO / FR / NFR | Business objective / Functional requirement (what the system does) / Non-functional requirement (how well it must work) |
| BR / RP       | Business rule / Report figure                                                                                           |
| Visit         | One car's stay, from check-in to check-out                                                                              |
| Tariff        | The owner's price rules: rate per billing unit and grace period                                                         |
| Invoice       | The fee record for one visit                                                                                            |
| Occupancy     | Share of spaces in use                                                                                                  |
| DEV / PROD    | The local test environment and the live environment on AWS                                                              |
| SLO           | Service level objective, the reliability target that is measured                                                        |
| RPO / RTO     | How much data may be lost, and how long recovery may take                                                               |
