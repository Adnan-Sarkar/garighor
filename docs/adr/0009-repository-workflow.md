# ADR 0009: Protect main and merge through pull requests

| Item    | Value                                                                                                                                                                                                    |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Status  | Accepted, approved at Checkpoint 1                                                                                                                                                                       |
| Version | 1.3                                                                                                                                                                                                      |
| Date    | 22 December 2026                                                                                                                                                                                         |
| Redmine | #659097, #660635, #659210, #664294                                                                                                                                                                       |
| Changes | **1.1:** version added to the header; the decision is unchanged<br>**1.2:** the ruleset also requires the CI check "All checks passed"<br>**1.3:** status set to Accepted after approval at Checkpoint 1 |

## Context

Every commit must be traceable to a Redmine ticket, and pushed history must never be rewritten (handbook section 5.1). The engineering lead reviews the repository.

## Options

| Option                           | For                               | Against                                    |
| -------------------------------- | --------------------------------- | ------------------------------------------ |
| Direct commits to main           | Fast                              | No review point; easy to break main        |
| Pull requests with merge commits | Full branch history on main       | Noisy history                              |
| Pull requests with squash merge  | One clean commit per Task on main | Branch commits are kept only on the branch |

## Decision

Protect `main` with a ruleset: pull request required, the CI check "All checks passed" required, no force push, no deletion, squash merge only. Work on `feature/<ticket>-<short-name>` from the latest `main`. Commit and pull request titles start with a verb and end with `(refs #<ticket>)`. Branches are kept after merge.

## Why

- `main` always matches merged, reviewed work.
- Each Task maps to one commit on `main`, so tickets, commits and time logs tell the same story.

## Consequences

- Each Task needs its own branch and pull request.
