# GariGhor

GariGhor is a parking management system for a single parking site. It replaces paper slips and cash records with digital check-in and check-out, automatic fee calculation and daily occupancy and revenue reports.

This repository is the application and platform for my YSD6 DevOps final project.

## Contents

| Section                                          | What you will find                  |
| ------------------------------------------------ | ----------------------------------- |
| [Users](#users)                                  | Who uses GariGhor                   |
| [Services](#services)                            | The six services and their ports    |
| [1. Install the tools](#1-install-the-tools)     | What to install first               |
| [2. Get the code](#2-get-the-code)               | Clone the repository                |
| [3. Start the app](#3-start-the-app)             | Start everything with one command   |
| [4. Open the app](#4-open-the-app)               | Sign in and see receipt emails      |
| [5. Check that it works](#5-check-that-it-works) | End-to-end check and gate simulator |
| [6. Stop the app](#6-stop-the-app)               | Stop everything and keep the data   |
| [Start again later](#start-again-later)          | Start the app on another day        |
| [Troubleshooting](#troubleshooting)              | Status, logs and common errors      |
| [Project tracking](#project-tracking)            | How work links to Redmine           |

## Users

- **Owner:** manages the parking site, rates and staff, and sees occupancy and revenue.
- **Caretaker:** checks cars in and out at the gate and collects the fee in cash.

Drivers do not log in. They can receive a receipt by email.

## Services

| Service         | Language | Port | Responsibility                         |
| --------------- | -------- | ---- | -------------------------------------- |
| users-api       | Node.js  | 3001 | Owner and caretaker accounts and login |
| spaces-api      | Node.js  | 3002 | Parking spaces and live free count     |
| sessions-api    | Python   | 3003 | Car check-in and check-out             |
| billing-api     | Python   | 3004 | Fee calculation and invoices           |
| notifier-worker | Python   | 3005 | Sends receipt emails in the background |
| web             | React    | 4173 | Gate screen and owner dashboard        |

Postgres (one database per service), Redis and Mailpit run in Docker Compose.

## Run it locally

All commands run in Git Bash on Windows, or in any Bash terminal on Linux and macOS.

### 1. Install the tools

- Docker Desktop with Docker Compose v2
- Node.js 22 or newer
- Python 3.12 or newer
- Git Bash on Windows (it includes `curl` and `openssl`)

Start Docker Desktop and wait until it says it is running.

### 2. Get the code

```bash
git clone https://github.com/Adnan-Sarkar/garighor.git
cd garighor
```

### 3. Start the app

```bash
bash scripts/run-local.sh up
```

The first start takes a few minutes. It creates `.env` with random passwords, starts Postgres, Redis and Mailpit, installs the packages for every service, then starts the five services and the web app one by one. It finishes with the message `GariGhor is running`.

### 4. Open the app

Find the owner's username and password:

```bash
grep OWNER_ .env
```

Open http://127.0.0.1:4173 and sign in with them.

Receipt emails go to Mailpit at http://127.0.0.1:8025. Mailpit keeps emails in memory, so they are cleared when the app stops.

### 5. Check that it works

Run the end-to-end check. It signs in as the owner, checks a car in and out, and confirms that the receipt email arrived. Every step should show `PASS`.

```bash
bash scripts/run-local.sh e2e
```

Run the gate simulator. It sends 30 cars through the gate and makes 10 gates race for the same car, then prints the counts and response times.

```bash
bash scripts/run-local.sh simulate 30
```

### 6. Stop the app

```bash
bash scripts/run-local.sh down
```

This stops all services and containers. Your data is kept.

### Start again later

Start Docker Desktop, open the `garighor` folder in Git Bash and run step 3 again. Later starts are faster because the packages are already installed.

### Troubleshooting

See which services are up:

```bash
bash scripts/run-local.sh status
```

Read the log of one service (use any service name from the table above):

```bash
bash scripts/run-local.sh logs sessions-api
```

Press `Ctrl+C` to stop reading the log. All logs are saved in the `.run/` folder.

| Message                                 | What to do                                                              |
| --------------------------------------- | ----------------------------------------------------------------------- |
| `Docker is not running`                 | Start Docker Desktop, wait until it is running, then run step 3 again   |
| `Node.js 22 or newer is required`       | Install a newer Node.js, open a new terminal, then run step 3 again     |
| `Python 3.12 or newer is required`      | Install Python 3.12, open a new terminal, then run step 3 again         |
| `<service> did not become ready`        | Read the last log lines it prints, fix the cause, then run step 3 again |
| `the site is full` during the e2e check | Check a car out in the web app, then run the check again                |

## Project tracking

Work is tracked in Redmine. Every commit message references its ticket with `refs #<ticket-id>`.
