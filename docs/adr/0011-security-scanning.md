# ADR 0011: Scan code, dependencies, configuration and images in the pipeline

| Item    | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Status  | Accepted, approved at Checkpoint 1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Version | 1.6                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Date    | 23 December 2026                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Redmine | #659097, #660635, #659210, #659214, #659215, #664294, #663920                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Changes | **1.1:** version added to the header; the decision is unchanged<br>**1.2:** tool versions, the Semgrep ruleset and the accepted Semgrep exceptions recorded; the Helm chart is rendered for the configuration scan<br>**1.3:** accepted Trivy finding in the Alertmanager image<br>**1.4:** accepted exceptions for the uptime check Lambda<br>**1.5:** status set to Accepted after approval at Checkpoint 1<br>**1.6:** Alertmanager scanned again before the final freeze, and the new findings accepted with reasons |

## Context

Must-have 4 requires every release to be security-checked, and must-have 7 requires no secrets in code or images. The assessment covers image quality and security checks (containers and supply chain) and the security checks in the release path. No paid third-party service may be used, and the repository is private.

## Options

| Option                           | For                                                                                                | Against                                   |
| -------------------------------- | -------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| GitHub CodeQL                    | Deep code analysis                                                                                 | Not free for private repositories         |
| Snyk                             | Broad coverage                                                                                     | Account and usage limits on the free tier |
| Checkov, Syft, separate scanners | Specialised tools                                                                                  | More tools to install and explain         |
| Semgrep, Trivy and gitleaks      | Free command-line tools with no account; Trivy covers dependencies, configuration, images and SBOM | Several reports to read in each run       |

## Decision

The pipeline runs:

- Semgrep for code-level security issues (SAST)
- gitleaks for secrets
- `trivy fs` for vulnerable npm and Python dependencies
- `trivy config` for misconfigurations in Dockerfiles, Terraform and Helm charts
- `trivy image` for vulnerabilities in each built image
- `trivy image --format cyclonedx` to produce an SBOM for each image, stored with the pipeline run

A blocking finding, a found secret, or a fixable HIGH or CRITICAL vulnerability or misconfiguration fails the run before anything reaches PROD.

## Why

- Every check is free and runs in the pipeline, not on the server.
- Trivy covers four checks with one tool, so fewer tools need to be maintained and explained.
- The SBOM records exactly what each released image contains.

## Consequences

- Findings in upstream base images must be fixed or upgraded before release (WBS 2.3.1).
- Accepted exceptions, if any, are listed with a reason in the repository.
- Pinned versions: Semgrep 1.189.0 (container image pinned by digest, default ruleset `p/default`), gitleaks 8.30.1 and Trivy 0.74.0 (downloads checked against their SHA-256 checksums).
- Trivy skips a Helm chart that does not render, so the configuration scan passes an image tag and the PROD values file to render the chart.
- Accepted Semgrep exceptions, each also accepted for Trivy or explained where it is set:

| Rule                                   | Where                                                               | Reason                                                                                                                                                                          |
| -------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `aws-subnet-has-public-ip-address`     | `platform/network.tf`, `nosemgrep` comment                          | The server needs a public IP at each start: no NAT gateway or Elastic IP (AWS guideline, ADR 0013, Trivy AWS-0164)                                                              |
| `aws-cloudwatch-log-group-unencrypted` | `storage/logs.tf` and `platform/monitoring.tf`, `nosemgrep` comment | Encrypted with the CloudWatch Logs service key; the trainee boundary allows no KMS actions (Trivy AWS-0017)                                                                     |
| `aws-lambda-x-ray-tracing-not-active`  | `platform/monitoring.tf`, `nosemgrep` comment                       | X-Ray tracing needs `xray:PutTraceSegments`, which the trainee boundary does not allow; the uptime check reports every run to CloudWatch metrics and logs (Trivy AWS-0066, LOW) |
| `express-check-csurf-middleware-usage` | `.github/workflows/ci.yml`, `--exclude-rule`                        | The APIs take a bearer token in the Authorization header and set no cookies, so CSRF does not apply; the application code is frozen after Checkpoint 1                          |

- Accepted Trivy image findings (upstream images that run unchanged in the cluster):

| Image                       | Finding                                                                                       | Reason                                                                                                                                       |
| --------------------------- | --------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `prom/alertmanager:v0.35.1` | CVE-2026-78661, HIGH, `golang.org/x/net` 0.61.0 (fixed in 0.62.0)                             | The affected HTML parser is used only by the Telegram notifier, which GariGhor does not configure (alerts go to SNS)                         |
| `prom/alertmanager:v0.35.1` | CVE-2026-97044, HIGH, `golang.org/x/net` 0.61.0 and Go 1.27.4 (fixed in 0.64.0 and Go 1.27.5) | A very long invalid host name can use extra CPU. Alertmanager only calls the AWS SNS address                                                 |
| `prom/alertmanager:v0.35.1` | CVE-2026-97048, CVE-2026-97049 and CVE-2026-97050, HIGH, Go 1.27.4 (fixed in Go 1.27.5)       | Crafted request headers or JSON can use extra memory or CPU. Port 9093 is closed to the internet, so such a request cannot come from outside |
| `prom/alertmanager:v0.35.1` | CVE-2026-97053, HIGH, Go 1.27.4 (fixed in Go 1.27.5)                                          | Needs an HTTPS proxy between Alertmanager and its target. No proxy is configured                                                             |

Alertmanager 0.35.1 was still the newest release on 23 December 2026. It is updated when a release with the fixes ships (ADR 0006). Trivy reports these six CVEs as seven findings for each program in the image (`alertmanager` and `amtool`), because CVE-2026-97044 is in two libraries.

- WBS 3.1.1 includes Semgrep; about one extra hour is expected, updated in Redmine if the estimate changes.
