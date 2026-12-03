#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT=$(pwd)
RUN_DIR=$ROOT/.run
SERVICES=(users-api:3001 spaces-api:3002 billing-api:3004 sessions-api:3003 notifier-worker:3005 web:4173)

say() { printf '%s\n' "$*"; }
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
is_windows() { [[ "${OSTYPE:-}" == msys* || "${OSTYPE:-}" == cygwin* ]]; }

usage() {
  cat <<'TEXT'
Usage: scripts/run-local.sh <command>

  up              start Postgres, Redis, Mailpit, all services and the web app
  down            stop the services and the containers (data is kept)
  status          show what is running
  logs <service>  follow the log of one service, e.g. logs sessions-api
  e2e             run the end-to-end check against the running app
  simulate [n]    run the gate simulator with n cars (default 20)
TEXT
}

need() { command -v "$1" >/dev/null 2>&1 || fail "$1 is required but was not found"; }

check_tools() {
  need docker
  need node
  need npm
  need curl
  need openssl
  docker info >/dev/null 2>&1 || fail "Docker is not running. Start Docker Desktop and try again"
  local major
  major=$(node -p 'process.versions.node.split(".")[0]')
  [ "$major" -ge 22 ] || fail "Node.js 22 or newer is required (found $(node -v))"
}

python_cmd() {
  if is_windows && command -v py >/dev/null 2>&1 && py -3.12 -c '' >/dev/null 2>&1; then
    echo "py -3.12"
    return
  fi
  local cmd
  for cmd in python3.12 python3 python; do
    if command -v "$cmd" >/dev/null 2>&1 && "$cmd" -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>/dev/null; then
      echo "$cmd"
      return
    fi
  done
  fail "Python 3.12 or newer is required"
}

venv_python() {
  if [ -x "$1/.venv/Scripts/python.exe" ]; then
    echo "$1/.venv/Scripts/python.exe"
  else
    echo "$1/.venv/bin/python"
  fi
}

load_env() {
  [ -f .env ] || { say "Creating .env with new random passwords"; scripts/init-env.sh >/dev/null; }
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
  export SITE_TIMEZONE=${SITE_TIMEZONE:-Asia/Dhaka}
}

install_node() {
  [ -d "$1/node_modules" ] && return
  say "Installing packages in $1"
  (cd "$1" && npm ci --no-audit --no-fund --loglevel=error)
}

install_python() {
  [ -d "$1/.venv" ] && return
  say "Creating Python environment in $1"
  local py
  py=$(python_cmd)
  (cd "$1" && $py -m venv .venv)
  "$(venv_python "$1")" -m pip install --quiet --disable-pip-version-check -r "$1/requirements.txt"
}

ready_url() {
  if [ "$1" = web ]; then echo "http://127.0.0.1:$2/"; else echo "http://127.0.0.1:$2/ready"; fi
}

is_ready() { curl -fsS -o /dev/null --max-time 2 "$(ready_url "$1" "$2")" 2>/dev/null; }

launch() {
  local name=$1 log=$RUN_DIR/$1.log
  case $name in
    users-api | spaces-api)
      (cd "services/$name" && nohup node src/server.js >"$log" 2>&1 &) ;;
    billing-api)
      (cd "services/$name" && nohup "$(venv_python .)" -m uvicorn app.main:create_app --factory \
        --host 127.0.0.1 --port 3004 --timeout-graceful-shutdown 10 >"$log" 2>&1 &) ;;
    sessions-api)
      (cd "services/$name" && nohup "$(venv_python .)" -m uvicorn app.main:create_app --factory \
        --host 127.0.0.1 --port 3003 --timeout-graceful-shutdown 10 >"$log" 2>&1 &) ;;
    notifier-worker)
      (cd "services/$name" && nohup "$(venv_python .)" -m app.worker >"$log" 2>&1 &) ;;
    web)
      (cd web && npm run build --silent >"$RUN_DIR/web-build.log" 2>&1 \
        && nohup node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 4173 --strictPort >"$log" 2>&1 &) ;;
  esac
}

wait_ready() {
  local name=$1 port=$2 tries=0
  until is_ready "$name" "$port"; do
    tries=$((tries + 1))
    if [ "$tries" -gt 60 ]; then
      say "$name did not become ready. Last lines of $RUN_DIR/$name.log:"
      tail -n 20 "$RUN_DIR/$name.log" 2>/dev/null || true
      fail "$name failed to start"
    fi
    sleep 1
  done
}

up() {
  check_tools
  load_env
  mkdir -p "$RUN_DIR"
  printf '*\n' >"$RUN_DIR/.gitignore"

  say "Starting Postgres, Redis and Mailpit"
  docker compose up -d --wait >/dev/null

  install_node services/users-api
  install_node services/spaces-api
  install_node web
  install_python services/sessions-api
  install_python services/billing-api
  install_python services/notifier-worker

  local entry name port
  for entry in "${SERVICES[@]}"; do
    name=${entry%%:*}
    port=${entry##*:}
    if is_ready "$name" "$port"; then
      say "  $name is already running on port $port"
      continue
    fi
    say "  starting $name"
    launch "$name"
    wait_ready "$name" "$port"
  done

  say ""
  say "GariGhor is running"
  say "  Web app   http://127.0.0.1:4173"
  say "  Mailpit   http://127.0.0.1:8025"
  say "  Sign in   ${OWNER_USERNAME:-owner} (password: OWNER_PASSWORD in .env)"
  say "  Logs      $RUN_DIR/<service>.log"
  say "  Stop      scripts/run-local.sh down"
}

port_pids() {
  if is_windows; then
    netstat -ano -p tcp | awk -v port=":$1" \
      '$1 == "TCP" && $4 == "LISTENING" && substr($2, length($2) - length(port) + 1) == port { print $5 }' | sort -u
  elif command -v lsof >/dev/null 2>&1; then
    lsof -t -iTCP:"$1" -sTCP:LISTEN 2>/dev/null || true
  else
    ss -ltnpH "sport = :$1" 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u
  fi
}

down() {
  local entry name port pid
  for entry in "${SERVICES[@]}"; do
    name=${entry%%:*}
    port=${entry##*:}
    for pid in $(port_pids "$port"); do
      say "  stopping $name"
      if is_windows; then
        taskkill //PID "$pid" //T //F >/dev/null 2>&1 || true
      else
        kill "$pid" 2>/dev/null || true
      fi
    done
  done
  say "Stopping Postgres, Redis and Mailpit (data is kept)"
  docker compose stop >/dev/null
}

status() {
  local entry name port
  for entry in "${SERVICES[@]}"; do
    name=${entry%%:*}
    port=${entry##*:}
    if is_ready "$name" "$port"; then
      printf '  %-16s up    http://127.0.0.1:%s\n' "$name" "$port"
    else
      printf '  %-16s down\n' "$name"
    fi
  done
  docker compose ps --format '  {{.Service}}: {{.Status}}'
}

case "${1:-}" in
  up) up ;;
  down) down ;;
  status) status ;;
  logs)
    [ -n "${2:-}" ] || fail "name a service, e.g. scripts/run-local.sh logs sessions-api"
    tail -n 50 -f "$RUN_DIR/$2.log" ;;
  e2e) node scripts/e2e.mjs ;;
  simulate) node scripts/simulate.mjs "${2:-20}" ;;
  *) usage ;;
esac
