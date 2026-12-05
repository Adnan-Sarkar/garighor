# ADR 0011: Scan code, dependencies, configuration and images in the pipeline

| Item | Value |
| ---- | ----- |
| Status | Proposed, for approval at Checkpoint 1 |
| Version | 1.1 |
| Date | 5 December 2026 |
| Redmine | #659097, #660635 |
| Changes | 1.1: version added to the header; the decision is unchanged |

## Context

Must-have 4 requires every release to be security-checked, and must-have 7 requires no secrets in code or images. The assessment covers image quality and security checks (containers and supply chain) and the security checks in the release path. No paid third-party service may be used, and the repository is private.

## Options

| Option | For | Against |
| ------ | --- | ------- |
| GitHub CodeQL | Deep code analysis | Not free for private repositories |
| Snyk | Broad coverage | Account and usage limits on the free tier |
| Checkov, Syft, separate scanners | Specialised tools | More tools to install and explain |
| Semgrep, Trivy and gitleaks | Free command-line tools with no account; Trivy covers dependencies, configuration, images and SBOM | Several reports to read in each run |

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
- WBS 3.1.1 includes Semgrep; about one extra hour is expected, updated in Redmine if the estimate changes.
