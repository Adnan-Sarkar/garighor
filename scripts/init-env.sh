#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")/.."
touch .env

added=0
while IFS='=' read -r name value || [ -n "$name" ]; do
  name=${name%$'\r'}
  value=${value%$'\r'}
  case "$name" in ''|'#'*) continue ;; esac
  if grep -q "^$name=" .env; then
    continue
  fi
  if [ "$value" = "change-me" ]; then
    value=$(openssl rand -hex 24)
  fi
  echo "$name=$value" >> .env
  added=$((added + 1))
done < .env.example

echo ".env ready, $added new value(s) added"