# ADR 0018: Serve the site over HTTPS with our own certificate

| Item    | Value                      |
| ------- | -------------------------- |
| Status  | Accepted, 23 December 2026 |
| Version | 1.0                        |
| Date    | 23 December 2026           |
| Redmine | #663919                    |
| Changes | **1.0:** first version     |

## Context

The site was opened over HTTP, so the owner and caretaker passwords crossed the internet without encryption. Port 443 was open and Traefik already answered on it, but with its built-in default certificate. PROD has no domain name: the project allows no paid domain or certificate, and the public IP changes at every start because an Elastic IP is not allowed (ADR 0013).

## Options

| Option                                                  | For                                                               | Against                                                                                                                                  |
| ------------------------------------------------------- | ----------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Our own certificate, HTTP sends the user to HTTPS       | Encrypted at once; free; no outside service; same in DEV and PROD | The browser shows a warning, because no public authority signed the certificate                                                          |
| Let's Encrypt certificate for the public IP             | No browser warning                                                | Valid for about six days and tied to one IP, so a new one is needed at every start; the morning start would depend on an outside service |
| Our own certificate, HTTP stays open without a redirect | Old links keep working                                            | A user who opens the HTTP address still sends the password without encryption                                                            |

## Decision

- Traefik serves the site and all APIs on port 443 only. Port 80 only answers with a redirect to HTTPS (`infra/helm/garighor/templates/ingress.yaml`).
- `scripts/create-secrets.sh` makes a self-signed certificate (RSA 2048, valid for 365 days) once in each cluster and stores it in the Secret `garighor-tls`. Later deploys keep it.
- The site is opened by IP address, so the browser sends no host name and Traefik uses its default certificate. A `TLSStore` makes our certificate the default one.
- The redirect is temporary (302), because the public IP changes and browsers must not remember it.

## Why

- Passwords and tokens are encrypted between the browser and the server, which is the main risk of HTTP.
- The private key is made inside the cluster and never leaves it: it is not in Git, Parameter Store or the Terraform state.
- The server starts every morning without waiting for an outside certificate service.
- DEV and PROD use the same chart and script, so the end-to-end check in DEV tests the same HTTPS setup.

## Consequences

- Browsers show a "not secure" warning at the first visit. The connection is encrypted, but the browser cannot prove who owns the server. The real fix is a domain name with a Let's Encrypt certificate, when the client has one.
- The end-to-end check trusts the DEV certificate by reading it from the cluster. The PROD smoke check and the uptime check use HTTPS without checking who signed the certificate.
- A new server gets a new certificate during the restore, without a manual step.
- To replace the certificate before it expires, delete the Secret `garighor-tls` and deploy again.
