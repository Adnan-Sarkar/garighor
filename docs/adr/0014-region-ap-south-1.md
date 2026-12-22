# ADR 0014: Run all AWS resources in one region, ap-south-1 (Mumbai)

| Item    | Value                                                                                    |
| ------- | ---------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 2                                                       |
| Version | 1.1                                                                                      |
| Date    | 22 December 2026                                                                         |
| Redmine | #659141, #664294                                                                         |
| Changes | **1.0:** first version<br>**1.1:** status set to Accepted after approval at Checkpoint 2 |

## Context

The AWS guideline (rule 1) says to choose one AWS region and keep everything in it, and the Handbook (§6.2) says to use only the assigned access, region and network range. Spec §6 and §7 say "the assigned region" and "one region" but do not name it. The trainee VPC allocation sheet records each trainee's region and VPC range. PROD needs one t3a.medium server, S3 buckets, ECR repositories and the other allowed services, all in the same region.

## Options

| Option                  | For                                                                                                                    | Against                                                                                |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| ap-south-1 (Mumbai)     | Lower t3a.medium price (0.0246 USD per hour); t3a.medium offered in all three availability zones; much closer to Dhaka | Other trainees use it too, so the VPC range must be registered on the allocation sheet |
| us-east-1 (N. Virginia) | Common default in AWS examples                                                                                         | Higher t3a.medium price (0.0376 USD per hour); far from Dhaka                          |
| More than one region    | Could survive a region outage                                                                                          | Not allowed: the AWS guideline requires one region                                     |

## Decision

Use ap-south-1 (Mumbai) for every GariGhor AWS resource. The server's subnet is in ap-south-1a (ADR 0013). The region is recorded with the VPC range 10.15.0.0/16 on row 15 of the trainee VPC allocation sheet.

## Why

- The t3a.medium server is the largest running cost, and in ap-south-1 it costs about 35% less than in us-east-1 (on-demand Linux prices from the AWS Pricing API, checked on 4 December 2026).
- The engineer and the reviewers work from Dhaka, so SSM sessions and Grafana port forwarding have lower latency from a nearby region.
- The S3 bucket of the data path test on 4 December (#659207) and the storage and platform layers on 7 December were all created in ap-south-1.

## Consequences

- Terraform's `region` variable and the AWS CLI profile `garighor` are set to ap-south-1; a resource in any other region would break the one-region rule.
- The server pulls images from ECR in the same region, so there is no cross-region transfer.
- Moving to another region later means destroying and rebuilding all three Terraform layers (ADR 0012) and updating the VPC allocation sheet.
- The prices above are on-demand list prices from 4 December 2026; the real cost comes from Cost Explorer.
