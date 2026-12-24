# ADR 0012: Split the Terraform code into bootstrap, storage and platform layers

| Item    | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 2                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| Version | 1.9                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Date    | 24 December 2026                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| Redmine | #659141, #659151, #659156, #659160, #659161, #659169, #664294, #663924, #659235, #659243                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Changes | **1.0:** first version<br>**1.1:** CI role added to `storage/`<br>**1.2:** Parameter Store parameters added to `storage/`<br>**1.3:** CloudWatch log groups added to `storage/`<br>**1.4:** EC2 server and the server start and stop schedules listed in `platform/`<br>**1.5:** schedule group moved to `storage/`<br>**1.6:** status set to Accepted after approval at Checkpoint 2<br>**1.7:** the old `data-test/` folder removed<br>**1.8:** Uptime check, alarms and schedule group permission updated<br>**1.9:** Runbook section number corrected |

## Context

ADR 0002 chose Terraform with state in `trainee-30243-garighor-s3-iac-state`. The PROD platform may be destroyed and rebuilt on weekends to prove recovery, but backups, raw data and container images must survive that. At handover every AWS resource must be destroyed, including the state bucket itself.

## Options

| Option                                                | For                                       | Against                                                           |
| ----------------------------------------------------- | ----------------------------------------- | ----------------------------------------------------------------- |
| One Terraform folder and one state                    | Simple; one plan for everything           | A weekend rebuild would also destroy backups, raw data and images |
| Terraform workspaces                                  | One code base                             | Shares one backend and code path; easy to destroy the wrong set   |
| Separate folders by lifetime, each with its own state | Each part is destroyed only when intended | Three folders to run in the right order                           |

## Decision

The AWS resources are split into three layers under `infra/terraform/`, each with its own state key in the state bucket:

| Folder       | Holds                                                                                                                                                                                                                                           | State key                     | Lifetime                   |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- | -------------------------- |
| `bootstrap/` | State bucket `trainee-30243-garighor-s3-iac-state`                                                                                                                                                                                              | `bootstrap/terraform.tfstate` | Whole project              |
| `storage/`   | Buckets `-s3-backup` and `-s3-data-raw`, ECR repositories `-ecr-<service>`, CI role `-role-ci`, parameters `/trainee-30243/garighor/*`, log groups `/trainee-30243/garighor/<part>`, schedule group `-schedulegroup-server`                     | `storage/terraform.tfstate`   | Whole project              |
| `platform/`  | VPC, subnet, internet gateway, route table, security group, role-app, instance profile, SNS topic, EC2 server `-ec2-app-01`, scheduler role `-role-scheduler` and the server schedules, uptime check `-lambda-uptime` and the CloudWatch alarms | `platform/terraform.tfstate`  | Can be rebuilt any weekend |

Each folder has a `versions.tf` (Terraform 1.10 or newer, AWS provider 6.x, lock file committed) and the same `providers.tf` (region ap-south-1 and the four default tags). `storage/` needs Terraform 1.11 or newer and the `random` provider, because its parameters use write-only arguments. State locking uses the S3 lock file (`use_lockfile = true`).

## Why

- Destroying `platform/` never touches backups, raw data or images; data comes back by restoring from the backup bucket (must-have 6).
- Every layer can be planned and applied on its own, so a change in one cannot surprise another.
- The handover order is clear and complete, so nothing is left behind.

## Consequences

- Handover destroy order: `platform`, then `storage`, then `bootstrap`. For `bootstrap`, the backend block is removed and the state moved to local with `terraform init -migrate-state` before `terraform destroy`. The steps are in the Operations Runbook (`docs/06-runbook.md`, section 12).
- Buckets use `force_destroy` and repositories use `force_delete`, so destroy also removes their contents; there is no `prevent_destroy`.
- `platform/` reads the backup bucket by its name, so `storage/` must be applied first.
- The CI role lives in `storage/` next to the ECR repositories it pushes to, so a weekend rebuild of `platform/` does not break the pipeline.
- The parameters live in `storage/` as well, so a weekend rebuild of `platform/` keeps the same secrets.
- The log groups live in `storage/` too, so a weekend rebuild of `platform/` keeps the last 7 days of logs.
- The server schedules live in `platform/` with the server they start and stop, so a rebuild of `platform/` creates them again for the new instance.
- Their schedule group lives in `storage/`. Deleting a group needs `scheduler:DeleteSchedule` on every schedule in it (`schedule/<group>/*`), which the trainee access policy did not allow on 11 December, so a rebuild of `platform/` must not delete it. A check on 23 December showed that the action is allowed now, so the final clean-up can delete the group with `storage/`.
- The one-off pipeline test folder `infra/terraform/data-test/` (#659207) was removed in #663924. Its test bucket was destroyed on 4 December, and the bucket name now belongs to `storage/`.
