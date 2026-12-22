# ADR 0015: Store container images in Amazon ECR

| Item    | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Status  | Accepted, approved at Checkpoint 2                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Version | 1.6                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Date    | 22 December 2026                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Redmine | #659141, #661554, #659159, #659214, #659212, #663918, #664294                                                                                                                                                                                                                                                                                                                                                                                                                        |
| Changes | **1.0:** first version<br>**1.1:** repositories for the hardened Postgres, Redis and Mailpit images (ADR 0016)<br>**1.2:** repository for the Helm chart<br>**1.3:** repository for the hardened Grafana image<br>**1.4:** Helm deploys each image by the digest its commit tag points to<br>**1.5:** PROD pulls with the kubelet ECR credential provider, no stored login<br>**1.6:** status set to Accepted after approval at Checkpoint 2; the CI role is named, as it now exists |

## Context

Must-have 4 requires a tested and security-checked path to PROD with rollback, and the project plan's acceptance check for it is that the DEV and PROD image digests match. Spec §2 and §6 say the pipeline pushes images to ECR and both DEV and PROD run them from there; spec §7 fixes one repository per image, named `trainee-30243-garighor-ecr-<service>`, with scan on push. The AWS guideline lists ECR for container images, and the Handbook allows nothing paid outside the assigned AWS account. GariGhor has nine images: the six application parts and the hardened Postgres, Redis and Mailpit images (ADR 0016).

## Options

| Option                    | For                                                                                                                                    | Against                                                                                                      |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Amazon ECR                | Named in the AWS guideline for container images; the server and CI get access through IAM roles, with no stored password; scan on push | Storage is charged per GB per month; pulls need a short-lived login token                                    |
| GitHub Container Registry | Next to the code; works well with GitHub Actions                                                                                       | A third-party service outside the AWS account; the server would need a stored access token                   |
| Docker Hub                | Widely used                                                                                                                            | A third-party service outside the AWS account; the server would need a stored access token; pull rate limits |

## Decision

| Setting      | Value                                                                                                                                                                                                                                                                                     |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Repositories | One private repository per image, `trainee-30243-garighor-ecr-<service>`: users-api, spaces-api, sessions-api, billing-api, notifier-worker, web, postgres, redis, mailpit and grafana; plus `trainee-30243-garighor-ecr-chart/garighor` for the Helm chart as an OCI artifact (ADR 0003) |
| Built by     | The storage layer (`infra/terraform/storage/`, ADR 0012)                                                                                                                                                                                                                                  |
| Tags         | Immutable: a pushed tag can never point to another image                                                                                                                                                                                                                                  |
| Scanning     | Scan on push                                                                                                                                                                                                                                                                              |
| Encryption   | KMS with the AWS-managed key                                                                                                                                                                                                                                                              |
| Lifecycle    | Keeps the 10 newest images in each repository                                                                                                                                                                                                                                             |
| Destroy      | `force_delete`, so the handover destroy also removes the images                                                                                                                                                                                                                           |

## Why

- Immutable tags make an image tag mean one exact image, so DEV and PROD run the same image and a rollback returns to exactly the earlier one.
- The server pulls with `-role-app` (ECR pull on `-ecr-*`, ADR 0013), and CI pushes with the CI role `trainee-30243-garighor-role-ci` (ADR 0008), so no registry password is stored anywhere.
- Scan on push adds a second check after the Trivy image scan in the pipeline (ADR 0011, spec §12).
- The lifecycle rule keeps storage, and so cost, small.
- The repositories are in the storage layer, so images survive a rebuild of the platform layer.

## Consequences

- ECR refuses a push of a tag that already exists, so every build needs a new tag; WBS 2.3.2 already plans one tag per commit.
- The deploy scripts look up the digest that each commit tag points to and Helm runs the image by that digest, so a part whose image did not change is not restarted (spec §8). Because tags are immutable, the tag and the digest always name the same image.
- A rollback can only go back to one of the 10 images still kept.
- The AWS-managed key needs the Trivy exception AWS-0033, listed in ADR 0013.
- ECR login tokens last 12 hours. A stored login ran out once and the pods could not pull after the morning start (Incident #663699). PROD now uses the kubelet ECR credential provider: the kubelet gets a fresh login with the server role for every pull, so nothing is stored that can run out. DEV has no AWS role and keeps the `ecr-pull` Secret, renewed by every DEV deploy.
- The chart repository also has immutable tags, so every chart change needs a new chart version.
