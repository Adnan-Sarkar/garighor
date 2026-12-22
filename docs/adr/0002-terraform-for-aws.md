# ADR 0002: Build AWS with Terraform and DEV with Vagrant

| Item    | Value                                                                                                                             |
| ------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 1                                                                                                |
| Version | 1.2                                                                                                                               |
| Date    | 22 December 2026                                                                                                                  |
| Redmine | #659097, #660635, #664294                                                                                                         |
| Changes | **1.1:** version added to the header; the decision is unchanged<br>**1.2:** status set to Accepted after approval at Checkpoint 1 |

## Context

Must-have 2 requires everything to be built from code, and the AWS guideline treats anything made in the console as a defect. Every AWS resource needs five tags and a name prefix, and every IAM role needs the trainee permissions boundary.

## Options

| Option             | For                                                                   | Against                                  |
| ------------------ | --------------------------------------------------------------------- | ---------------------------------------- |
| AWS CloudFormation | Native to AWS                                                         | AWS only; nothing for the DEV VM         |
| Pulumi             | Real programming languages                                            | Extra runtime and state service to learn |
| Terraform          | Widely used; default tags set once in the provider; plan before apply | State must be stored and protected       |

## Decision

Use Terraform for all AWS resources, with state in the private bucket `trainee-30243-garighor-s3-iac-state`. Use a Vagrantfile and the shared k3s install script for the DEV VM.

## Why

- Default tags in the AWS provider put the five required tags on every resource automatically.
- `terraform plan` shows every change before it is made; `terraform destroy` supports the handover clean-up.
- Both environments can be destroyed and rebuilt from the repository.

## Consequences

- The state bucket must exist before the first apply and is created once by a small bootstrap step in code.
- Every IAM role definition must include the permissions boundary, or AWS refuses it.
