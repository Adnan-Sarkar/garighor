# GariGhor

GariGhor is a parking management system for a single parking site. It replaces paper slips and cash records with digital check-in and check-out, automatic fee calculation and daily occupancy and revenue reports.

This repository is the application and platform for my YSD6 DevOps final project.

## Users

- **Owner:** manages the parking site, rates and staff, and sees occupancy and revenue.
- **Caretaker:** checks cars in and out at the gate and collects the fee.

Drivers do not log in. They can receive a receipt by email.

## Services

| Service         | Language | Responsibility                         |
| --------------- | -------- | -------------------------------------- |
| users-api       | Node.js  | Owner and caretaker accounts and login |
| spaces-api      | Node.js  | Parking spaces and live free count     |
| sessions-api    | Python   | Car check-in and check-out             |
| billing-api     | Python   | Fee calculation and payment records    |
| notifier-worker | Python   | Sends receipt emails in the background |
| web             | React    | Gate screen and owner dashboard        |

## Project tracking

Work is tracked in Redmine. Every commit message references its ticket with `refs #<ticket-id>`.

## Status

Project setup. Run instructions will be added as each service is built.
