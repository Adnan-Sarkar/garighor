# ADR 0001: Run Kubernetes as single-node k3s in DEV and PROD

| Item    | Value                                                                                                                             |
| ------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 1                                                                                                |
| Version | 1.2                                                                                                                               |
| Date    | 22 December 2026                                                                                                                  |
| Redmine | #659097, #660635, #664294                                                                                                         |
| Changes | **1.1:** version added to the header; the decision is unchanged<br>**1.2:** status set to Accepted after approval at Checkpoint 1 |

## Context

Must-haves 1 and 3 require every part to run in containers on Kubernetes in both DEV and PROD. The AWS guideline allows one t3a.medium server (2 vCPU, 4 GB memory) with no load balancer, NAT gateway or Elastic IP. DEV runs on the engineer's laptop.

## Options

| Option                                          | For                                                            | Against                                                           |
| ----------------------------------------------- | -------------------------------------------------------------- | ----------------------------------------------------------------- |
| Amazon EKS                                      | Managed control plane                                          | Not in the allowed services; control plane and load balancer cost |
| kubeadm                                         | Standard upstream Kubernetes                                   | Heavier on one 4 GB node; more to install and maintain            |
| Minikube or kind in DEV, something else in PROD | Easy on a laptop                                               | DEV and PROD would differ                                         |
| k3s on both                                     | Small memory footprint, single binary, bundled Traefik ingress | Single node: no node-level redundancy                             |

## Decision

Run k3s as a single-node cluster on the PROD EC2 server and inside the DEV Vagrant VM, installed by the same script.

## Why

- Real, certified Kubernetes that fits the one-server rule and leaves memory for the application and monitoring.
- Bundled Traefik takes web traffic on the server's own ports 80 and 443, so no load balancer is needed.
- One install script for both environments keeps DEV and PROD the same.

## Consequences

- A server failure stops PROD until it restarts; this is covered by the CloudWatch alarm, the restore drill and the rebuild-from-code test.
- Failure tests are pod, database and server level, not node failover.
- Memory requests and limits must be set on every pod and measured in Week 2.
