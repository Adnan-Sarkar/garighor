# ADR 0017: Run the PROD server with unlimited CPU credits

| Item    | Value                                                                                                                                                                                                                                                                                 |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved by the instructor on 18 December 2026                                                                                                                                                                                                                              |
| Version | 1.3                                                                                                                                                                                                                                                                                   |
| Date    | 23 December 2026                                                                                                                                                                                                                                                                      |
| Redmine | #659221, #663744, #664292, #659227, #659235                                                                                                                                                                                                                                           |
| Changes | **1.0:** first version<br>**1.1:** the credit balance alarm replaced by an alarm on billed extra credits, as the instructor asked on 21 December 2026<br>**1.2:** the recovery drill reference points to the Recovery Plan and Test Report<br>**1.3:** First billed CPU credits added |

## Context

The PROD server is one t3a.medium (ADR 0001, ADR 0014). In standard credit mode it earns credits for 20% of each vCPU and slows down to that level when its credits run out. This happened several times:

- 15 December: a release ran with no credits left, CPU steal was about 80% and the load about 39, so the new pods did not become Ready and Helm rolled the release back.
- Recovery drill on 14 December (Recovery Plan and Test Report, `docs/07-recovery.md`, section 5): credit balance close to zero, load 41.58 and CPU steal 78% during startup.
- 18 December: the `cpu-credits-low` alarm emailed during the working day.

The server stops every evening, so each morning start, release and restore begins with few credits. The instance type cannot change: the AWS guideline allows one t3a.medium.

## Options

| Option                             | For                                                                                              | Against                                                                      |
| ---------------------------------- | ------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| Keep standard mode                 | No extra cost                                                                                    | The server slows to 20% when credits run out; releases and restores can fail |
| Unlimited mode                     | Full speed when credits run out; no change to the instance type; changed in place with Terraform | Extra CPU use above the baseline is billed                                   |
| A larger or non-burstable instance | Steady CPU                                                                                       | Not allowed by the AWS guideline                                             |

## Decision

The PROD server runs in unlimited mode: `cpu_credits = "unlimited"` in `infra/terraform/platform/ec2.tf`. The change is made with Terraform on the running server, without a restart. The instructor approved it on 18 December 2026, on condition that the cost is shown in the cost check.

## Why

- A release, a restore or the morning start no longer slows down because credits ran out.
- It is the only option that keeps the one allowed instance type.
- Extra cost only appears when the CPU is above the baseline for longer than the earned credits cover.

## Consequences

- When the server uses more CPU than its earned credits, AWS bills the extra credits (surplus credits) per vCPU-hour. Surplus credits still owed when the server stops each evening are billed at the stop.
- The cost is visible in Cost Explorer under the CPU credits usage type, and is reported in the cost check and in `docs/08-cost-report.md`.
- The `cpu-credits-low` alarm (credit balance below 20) was always in alarm in unlimited mode, because a low balance is normal there. On 22 December it was replaced by `cpu-credits-charged`: it watches `CPUSurplusCreditsCharged` (Sum over 5 minutes above 0), so it stays OK in normal use and fires only when AWS bills extra credits. AWS bills them when they exceed what the server can earn in 24 hours, or when the server stops. This was billed first on 22 December, a day with two server rebuilds: about 56 credits, 0.05 USD. The last 30 were settled at the 19:00 stop, and the alarm email came at 19:07.
- The DEV VM is not affected.
