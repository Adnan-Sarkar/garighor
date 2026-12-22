# ADR 0004: Run one Postgres in the cluster with a database per service

| Item    | Value                                                                                                                             |
| ------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 1                                                                                                |
| Version | 1.2                                                                                                                               |
| Date    | 22 December 2026                                                                                                                  |
| Redmine | #659097, #660635, #664294                                                                                                         |
| Changes | **1.1:** version added to the header; the decision is unchanged<br>**1.2:** status set to Accepted after approval at Checkpoint 1 |

## Context

Each API service owns its data (handbook section 3.1). The AWS guideline does not list Amazon RDS among the allowed services and allows one server with 4 GB of memory.

## Options

| Option                                    | For                                                    | Against                                        |
| ----------------------------------------- | ------------------------------------------------------ | ---------------------------------------------- |
| Amazon RDS                                | Managed backups and patching                           | Not in the allowed services; extra cost        |
| One Postgres per service                  | Strong isolation                                       | Four instances do not fit in the memory budget |
| One Postgres, four databases, four logins | Fits the server; ownership enforced by separate logins | One instance is a shared point of failure      |

## Decision

Run one Postgres instance in the cluster with `users_db`, `spaces_db`, `sessions_db` and `billing_db`, each owned by its own login, with CONNECT revoked from PUBLIC.

## Why

- No service can read another service's tables.
- Memory use stays within the server's budget.
- The same layout already runs locally with Docker Compose.

## Consequences

- Backups and restore are the platform's responsibility: hourly `pg_dump` to S3 (RPO 1 hour) and a restore drill (Technical Specification, section 11).
- Data lives on the server's EBS volume, which is kept when the server stops.
