#!/usr/bin/env bash
# Smoke check of PROD after a deploy, run on the server by server-deploy.sh.
# Every request goes through Traefik over HTTPS, the same ingress the gate uses, and only reads data.
# --insecure: the certificate is our own, so curl cannot check who signed it. The requests stay
# inside the server.
# Usage: bash smoke-check.sh

set -euo pipefail

NAMESPACE="garighor"
TRIES=6
WAIT_SECONDS=10

export PATH="/usr/local/bin:/usr/bin:/bin:/snap/bin"
export KUBECONFIG="/etc/rancher/k3s/k3s.yaml"

# Print the HTTP status of a GET request through the ingress (with the token once signed in).
get_status() {
  if [ -n "$TOKEN" ]; then
    curl --silent --insecure --output /dev/null --write-out "%{http_code}" --max-time 10 \
      --header "Authorization: Bearer $TOKEN" "https://$INGRESS_IP$1" || true
  else
    curl --silent --insecure --output /dev/null --write-out "%{http_code}" --max-time 10 \
      "https://$INGRESS_IP$1" || true
  fi
}

# Ask the same path a few times, because Traefik can need some seconds after a deploy.
check() {
  local name="$1"
  local path="$2"
  local expected="$3"
  local status="000"
  for try in $(seq 1 "$TRIES"); do
    status=$(get_status "$path")
    if [ "$status" = "$expected" ]; then
      echo "   PASS  $name ($status)"
      return 0
    fi
    echo "   wait  $name: got $status, expected $expected (try $try of $TRIES)"
    sleep "$WAIT_SECONDS"
  done
  echo "   FAIL  $name: got $status, expected $expected"
  return 1
}

echo "Smoke check through the ingress"

INGRESS_IP=$(kubectl get service traefik --namespace kube-system --output jsonpath='{.spec.clusterIP}')
echo "   Traefik: $INGRESS_IP"

TOKEN=""
check "web start page" "/" "200"
check "requests without a token are refused" "/api/v1/sessions?status=open" "401"

echo "   Signing in as the owner"
OWNER_USERNAME=$(kubectl get secret users-api --namespace "$NAMESPACE" \
  --output jsonpath='{.data.OWNER_USERNAME}' | base64 --decode)
OWNER_PASSWORD=$(kubectl get secret users-api --namespace "$NAMESPACE" \
  --output jsonpath='{.data.OWNER_PASSWORD}' | base64 --decode)

# printf is a shell builtin, so the password never shows in the process list
LOGIN_REPLY=$(printf '{"username":"%s","password":"%s"}' "$OWNER_USERNAME" "$OWNER_PASSWORD" \
  | curl --silent --insecure --max-time 10 --header "Content-Type: application/json" \
    --data @- "https://$INGRESS_IP/api/v1/auth/login" || true)
unset OWNER_PASSWORD

TOKEN=$(echo "$LOGIN_REPLY" | sed -n 's/.*"token" *: *"\([^"]*\)".*/\1/p')
if [ -z "$TOKEN" ]; then
  echo "   FAIL  owner sign-in: no token"
  exit 1
fi
echo "   PASS  owner sign-in"

check "spaces" "/api/v1/spaces" "200"
check "open visits" "/api/v1/sessions?status=open" "200"
check "invoices" "/api/v1/invoices?limit=1" "200"
check "tariff" "/api/v1/tariff" "200"

echo "Smoke check passed"
