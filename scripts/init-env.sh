#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ -f .env ]; then
  echo ".env already exists, keeping it"
  exit 0
fi

while IFS='=' read -r name value || [ -n "$name" ]; do
  name=${name%$'\r'}
  value=${value%$'\r'}
  case "$name" in ''|'#'*) continue ;; esac
  if [ "$value" = "change-me" ]; then
    value=$(openssl rand -hex 24)
  fi
  echo "$name=$value" >> .env
done < .env.example

echo ".env created"