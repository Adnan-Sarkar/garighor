# ADR 0013: Network and security choices for the PROD platform

| Item    | Value                                                                                                                                                                                       |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 2                                                                                                                                                          |
| Version | 1.3                                                                                                                                                                                         |
| Date    | 24 December 2026                                                                                                                                                                            |
| Redmine | #659141, #664294, #659235, #659243                                                                                                                                                          |
| Changes | **1.0:** first version<br>**1.1:** status set to Accepted after approval at Checkpoint 2<br>**1.2:** Server role and consequences updated<br>**1.3:** Reason for no VPC Flow Logs corrected |

## Context

The PROD platform (`infra/terraform/platform/`, ADR 0012) must follow the AWS guideline: one region, no NAT gateway, Elastic IP or load balancer, five tags on every resource, and the trainee permissions boundary on every role. The AWS account is shared by 18 trainees: each trainee registers one VPC range on the trainee VPC allocation sheet, and the BJIT isolation policy on the trainee user only allows changes to resources that carry the user's own `Owner` tag. Spec §7 fixes the names and requires inbound 80 and 443 only, with no SSH.

## Options

| Topic                | Option                                | For                                    | Against                                                                        |
| -------------------- | ------------------------------------- | -------------------------------------- | ------------------------------------------------------------------------------ |
| Server address       | Elastic IP                            | Address never changes                  | Not allowed by the AWS guideline                                               |
| Server address       | Public IP given at each start         | Free and allowed                       | The address changes every morning                                              |
| Security group rules | Separate rule resources               | Each rule can be changed on its own    | Denied by the isolation policy: a new rule has no `Owner` tag                  |
| Security group rules | Rules inside the security group       | Allowed, because the group has the tag | Rules carry no tags of their own                                               |
| Alert topic          | Encrypted with the AWS-managed key    | Encrypted at rest at no cost           | CloudWatch alarms cannot publish to it, so the server-down alert would be lost |
| Alert topic          | Encrypted with a customer-managed key | Encrypted and works with CloudWatch    | Needs KMS, which ADR 0005 and the boundary rule out                            |
| Alert topic          | Not encrypted at rest                 | Works with CloudWatch and Alertmanager | Alert text is stored by SNS without a key                                      |

## Decision

| Area           | Decision                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Network        | VPC `trainee-30243-garighor-vpc-main` 10.15.0.0/16, registered on the allocation sheet; one public subnet `-subnet-public-a` 10.15.1.0/24 in ap-south-1a, where t3a.medium is offered; internet gateway; no NAT gateway                                                                                                                                                                                                                         |
| Server address | Public IP given at each start (`map_public_ip_on_launch`)                                                                                                                                                                                                                                                                                                                                                                                       |
| Default group  | The VPC's default security group has no rules, so nothing can use it by accident                                                                                                                                                                                                                                                                                                                                                                |
| Security group | `-sg-app` allows inbound 80 and 443 and outbound 80 and 443 only; no 22, no 6443; rules are written inside the group                                                                                                                                                                                                                                                                                                                            |
| Flow logs      | Not enabled                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Server role    | `-role-app` with the boundary: ECR pull for `-ecr-*`, read and write (no delete) on `-s3-backup`, `ssm:GetParameter` on the eleven PROD parameters only (ADR 0005), list, read and add files (no delete) in `-s3-data-raw` for the daily export (ADR 0007), `sns:Publish` on the alerts topic only (ADR 0006), the SSM agent, logs under `/trainee-30243/garighor/`; `*` only where AWS has no resource-level permission (ECR login, SSM agent) |
| Alert topic    | `-sns-alerts`, not encrypted at rest, with an email subscription                                                                                                                                                                                                                                                                                                                                                                                |
| Alert email    | Kept in the git-ignored `terraform.tfvars`; `terraform.tfvars.example` is committed; Terraform asks for the address if it is missing, and a validation rule rejects an invalid or example address                                                                                                                                                                                                                                               |

## Why

- Every choice stays inside the AWS guideline, the boundary and the isolation policy, so `terraform apply` runs without manual steps.
- Only ports 80 and 443 are open; administration goes through SSM (must-have 7, minimal exposure).
- The server-down alarm (spec §10) keeps working because the topic can receive CloudWatch messages.
- No personal data is in the repository.

## Consequences

- Trivy exceptions, each with its reason in a comment above the resource (ADR 0011):

| Check    | Where              | Reason                                                        |
| -------- | ------------------ | ------------------------------------------------------------- |
| AWS-0089 | All S3 buckets     | No access-logging bucket; low risk for private buckets        |
| AWS-0132 | All S3 buckets     | AWS-managed key, no customer-managed key (ADR 0005)           |
| AWS-0033 | ECR repositories   | AWS-managed key, no customer-managed key (ADR 0005)           |
| AWS-0164 | Public subnet      | Public IP needed without NAT or Elastic IP                    |
| AWS-0107 | `-sg-app` inbound  | Public web app on 80 and 443                                  |
| AWS-0104 | `-sg-app` outbound | ECR, SSM, S3, CloudWatch and packages over the internet       |
| AWS-0095 | `-sns-alerts`      | CloudWatch alarms cannot publish to an AWS-managed-key topic  |
| AWS-0178 | `-vpc-main`        | One server, two open ports; application logs go to CloudWatch |

- The public address changes at each start, so the current address must be read from AWS after the morning start.
- The boundary has no `sts:AssumeRole`, so role-app cannot use a separate export role. The daily export therefore uses role-app itself, with access to the raw data bucket only for listing, reading and adding files (ADR 0007).
- Alertmanager on PROD sends its alerts with role-app, which may publish only to `-sns-alerts` (ADR 0006).
- After a fresh clone, `terraform.tfvars.example` is copied to `terraform.tfvars` and the alert address is filled in once. Every rebuild makes a new email subscription, which must be confirmed from the email.
