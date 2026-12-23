# ADR 0016: Harden the Postgres, Redis, Mailpit and Grafana images on top of the official images

| Item    | Value                                                                                                                                                                                                                                  |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 2                                                                                                                                                                                                     |
| Version | 1.3                                                                                                                                                                                                                                    |
| Date    | 23 December 2026                                                                                                                                                                                                                       |
| Redmine | #661554, #659214, #664294, #659229                                                                                                                                                                                                     |
| Changes | **1.0:** first version<br>**1.1:** Grafana image added (WBS 3.2.1)<br>**1.2:** status set to Accepted after approval at Checkpoint 2<br>**1.3:** base images updated after the scan before the final freeze; Grafana findings accepted |

## Context

ADR 0011 fails a run on any fixable HIGH or CRITICAL vulnerability, and spec §12 requires images to run as non-root users. ADR 0004 runs Postgres in the cluster, and Redis and Mailpit run there too. Trivy 0.74.0 (HIGH and CRITICAL, fixable only) found on 9 December 2026:

| Image                      | Findings | Where                                                                                    |
| -------------------------- | -------- | ---------------------------------------------------------------------------------------- |
| `postgres:18.7-alpine3.25` | 26       | All in `gosu`, a helper tool built with an old Go version; the Alpine packages are clean |
| `postgres:19.0-alpine3.25` | 26       | The same `gosu`                                                                          |
| `redis:8.10.5-alpine3.23`  | 3        | Alpine packages                                                                          |
| `axllent/mailpit:v1.34.1`  | 7        | Alpine packages; the Mailpit program itself is clean                                     |

On 15 December 2026 (#659214) the same scan found 9 in `grafana/grafana:13.4.0`, the newest release: 7 in Alpine packages (busybox, openssl) and 2 in the bundled Tempo data source plugin, which GariGhor does not use. The Prometheus image is clean. Alertmanager is not part of this decision (see ADR 0006).

Redis 8.10.5 and Mailpit v1.34.1 were the newest releases on 9 December 2026, and Postgres 18.7 was the newest release of Postgres 18. The official Mailpit image runs as root, and in Compose Redis also ran as root, because its command starts with `sh` and the image's start script only switches users for `redis-server`.

On 23 December 2026 (#659229) all running images were scanned again, and CVEs published after the build were found in every one. Postgres 18.7 and Redis 8.10.5 moved to the newest digest of the same version, and Mailpit moved to v1.35.1, because v1.34.1 also had findings in the program itself. The rebuilt images are clean. Grafana stays as it is: 13.4.1, the newest release, has the same Go findings, so a new build would not pass the scan either (ADR 0011).

## Options

| Option                                            | For                                                                                                      | Against                                                                                                                                                                                                       |
| ------------------------------------------------- | -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Official images as they are                       | No extra files                                                                                           | Fail the ADR 0011 gate; Mailpit runs as root                                                                                                                                                                  |
| A newer tag                                       | Nothing to maintain                                                                                      | Postgres 19.0 has the same 26 findings; Redis and Mailpit are already on their newest release                                                                                                                 |
| Wait for the publishers to rebuild                | No work                                                                                                  | No date, and the images are needed for the Helm charts this week                                                                                                                                              |
| Docker Hardened Images (free since December 2025) | Minimal images from Docker, rebuilt for security fixes                                                   | Pulling needs a Docker account login on every machine and in CI; no Mailpit image, so one thin layer would still be needed; a different image from the one the Compose stack and init script were tested with |
| Bitnami or Chainguard                             | Images hardened by the publisher                                                                         | Bitnami stopped its free versioned images in 2025; Chainguard's free tier offers only the `latest` tag, so the version cannot be pinned                                                                       |
| A thin layer on each official image               | Same trusted upstream image and behaviour; small files that are easy to read; no account or login needed | Fixes depend on the build day and the base digest must be updated by hand                                                                                                                                     |

## Decision

| Setting      | Value                                                                                                           |
| ------------ | --------------------------------------------------------------------------------------------------------------- |
| Files        | `infra/postgres/Dockerfile`, `infra/redis/Dockerfile`, `infra/mailpit/Dockerfile`, `infra/grafana/Dockerfile`   |
| Base         | The official image, pinned by tag and digest                                                                    |
| Fixes        | `apk upgrade`; `gosu` removed from the Postgres image; the unused Tempo plugin removed from the Grafana image   |
| User         | Numeric non-root user: Postgres 70:70, Redis 999:1000, Mailpit 65534:65534 (`nobody`), Grafana 472:472          |
| Health check | `pg_isready`, `redis-cli ping`, `mailpit readyz` and Grafana `/api/health`                                      |
| Registry     | `trainee-30243-garighor-ecr-postgres`, `-redis`, `-mailpit` and `-grafana` in the storage layer (ADR 0015)      |
| Local use    | `compose.yaml` builds the three data store images as `garighor/<name>:local`; Grafana runs only in the clusters |

## Why

- The findings sit in a helper tool and in Alpine packages, not in Postgres, Redis or Mailpit, so the smallest fix is to update the packages and delete `gosu`.
- The official start scripts call `gosu` or switch users only when they run as root, so running as the image's own user works without changing them.
- A digest pin means every build starts from the exact base that was scanned and tested.
- A numeric user lets Kubernetes check `runAsNonRoot`.
- No new account, login or paid service is needed, on a laptop or in CI.

## Consequences

- `apk upgrade` gets the fixes available on the build day, so CI builds each image once and DEV and PROD run that same image from ECR (WBS 2.3.2).
- A new upstream release means updating the tag and digest by hand, then building and scanning again.
- A Redis volume made by the old root image needs a one-time `chown` to 999:1000 before the new image can write to it.
- The Helm charts must run these pods as the same users and give the data volumes the matching group (WBS 2.4.1).
- Once the official images are clean, the layer can be dropped and the official image used directly.
