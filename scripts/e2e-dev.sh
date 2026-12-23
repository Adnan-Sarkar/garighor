#!/usr/bin/env bash
# End-to-end check against DEV, run on the self-hosted runner inside the VM after the DEV deploy.
# Usage: bash scripts/e2e-dev.sh

set -euo pipefail

PARAMETER_PATH="/trainee-30243/garighor/dev"

echo "1. Reading the owner login from the DEV parameters"

OWNER_USERNAME=$(aws ssm get-parameter --region ap-south-1 \
  --name "$PARAMETER_PATH/owner-username" \
  --query Parameter.Value --output text)

OWNER_PASSWORD=$(aws ssm get-parameter --region ap-south-1 \
  --name "$PARAMETER_PATH/owner-password" \
  --with-decryption \
  --query Parameter.Value --output text)

export OWNER_USERNAME OWNER_PASSWORD

echo "2. Finding the address of the DEV node"

NODE_IP=$(kubectl get nodes --output jsonpath='{.items[0].status.addresses[0].address}')
echo "   $NODE_IP"

echo "3. Opening a local port to Mailpit"

kubectl port-forward --namespace garighor service/mailpit 8025:8025 > /dev/null 2>&1 &
FORWARD_PID=$!
trap 'kill "$FORWARD_PID"; rm -f garighor-tls.crt' EXIT
sleep 5

echo "4. Reading the HTTPS certificate, so Node.js trusts it"

kubectl get secret garighor-tls --namespace garighor \
  --output jsonpath='{.data.tls\.crt}' | base64 --decode > garighor-tls.crt
export NODE_EXTRA_CA_CERTS="$PWD/garighor-tls.crt"

echo "5. Checking that HTTP sends the browser to HTTPS"

HTTP_STATUS=$(curl --silent --output /dev/null --write-out "%{http_code}" "http://$NODE_IP/")
echo "   HTTP answers $HTTP_STATUS"
if [ "$HTTP_STATUS" != "302" ]; then
  echo "Expected 302, a redirect to HTTPS"
  exit 1
fi

echo "6. Running the end-to-end check"

export USERS_URL="https://$NODE_IP"
export SPACES_URL="https://$NODE_IP"
export SESSIONS_URL="https://$NODE_IP"
export BILLING_URL="https://$NODE_IP"
export MAILPIT_URL="http://127.0.0.1:8025"

node scripts/e2e.mjs
