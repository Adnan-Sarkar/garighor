#!/usr/bin/env bash

set -euo pipefail

NAMESPACE="garighor"
PARAMETER_PATH="/trainee-30243/garighor"

# Use the supplied parameter path if provided.
if [ $# -gt 0 ]; then
  PARAMETER_PATH="$1"
fi

# Allow only the DEV and PROD parameter paths.
if [ "$PARAMETER_PATH" != "/trainee-30243/garighor" ] && [ "$PARAMETER_PATH" != "/trainee-30243/garighor/dev" ]; then
  echo "Invalid parameter path: $PARAMETER_PATH"
  exit 1
fi

# Read a parameter without printing its value.
read_parameter() {
  MSYS_NO_PATHCONV=1 aws ssm get-parameter \
    --region ap-south-1 \
    --name "$PARAMETER_PATH/$1" \
    --with-decryption \
    --query Parameter.Value \
    --output text | tr -d '\r'
}

echo "1. Reading parameters from $PARAMETER_PATH"

POSTGRES_PASSWORD=$(read_parameter postgres-password)
USERS_DB_PASSWORD=$(read_parameter users-db-password)
SPACES_DB_PASSWORD=$(read_parameter spaces-db-password)
SESSIONS_DB_PASSWORD=$(read_parameter sessions-db-password)
BILLING_DB_PASSWORD=$(read_parameter billing-db-password)
REDIS_PASSWORD=$(read_parameter redis-password)
JWT_SECRET=$(read_parameter jwt-secret)
OWNER_USERNAME=$(read_parameter owner-username)
OWNER_PASSWORD=$(read_parameter owner-password)
GRAFANA_ADMIN_PASSWORD=$(read_parameter grafana-admin-password)

echo "2. Checking the Kubernetes namespace"

if ! kubectl get namespace "$NAMESPACE" > /dev/null 2>&1; then
  kubectl create namespace "$NAMESPACE"
fi

echo "3. Removing old Secrets"

kubectl delete secret postgres redis users-api spaces-api sessions-api billing-api notifier-worker grafana \
  --namespace "$NAMESPACE" \
  --ignore-not-found

echo "4. Creating Kubernetes Secrets"

kubectl create secret generic postgres --namespace "$NAMESPACE" \
  --from-literal=POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
  --from-literal=USERS_DB_PASSWORD="$USERS_DB_PASSWORD" \
  --from-literal=SPACES_DB_PASSWORD="$SPACES_DB_PASSWORD" \
  --from-literal=SESSIONS_DB_PASSWORD="$SESSIONS_DB_PASSWORD" \
  --from-literal=BILLING_DB_PASSWORD="$BILLING_DB_PASSWORD"

kubectl create secret generic redis --namespace "$NAMESPACE" \
  --from-literal=REDIS_PASSWORD="$REDIS_PASSWORD"

kubectl create secret generic users-api --namespace "$NAMESPACE" \
  --from-literal=USERS_DB_PASSWORD="$USERS_DB_PASSWORD" \
  --from-literal=JWT_SECRET="$JWT_SECRET" \
  --from-literal=OWNER_USERNAME="$OWNER_USERNAME" \
  --from-literal=OWNER_PASSWORD="$OWNER_PASSWORD"

kubectl create secret generic spaces-api --namespace "$NAMESPACE" \
  --from-literal=SPACES_DB_PASSWORD="$SPACES_DB_PASSWORD" \
  --from-literal=JWT_SECRET="$JWT_SECRET"

kubectl create secret generic sessions-api --namespace "$NAMESPACE" \
  --from-literal=SESSIONS_DB_PASSWORD="$SESSIONS_DB_PASSWORD" \
  --from-literal=JWT_SECRET="$JWT_SECRET"

kubectl create secret generic billing-api --namespace "$NAMESPACE" \
  --from-literal=BILLING_DB_PASSWORD="$BILLING_DB_PASSWORD" \
  --from-literal=REDIS_PASSWORD="$REDIS_PASSWORD" \
  --from-literal=JWT_SECRET="$JWT_SECRET"

kubectl create secret generic notifier-worker --namespace "$NAMESPACE" \
  --from-literal=REDIS_PASSWORD="$REDIS_PASSWORD"

kubectl create secret generic grafana --namespace "$NAMESPACE" \
  --from-literal=GF_SECURITY_ADMIN_PASSWORD="$GRAFANA_ADMIN_PASSWORD"

echo "5. Making the HTTPS certificate if it is missing"

# The private key stays in this cluster: it is never in Git, Parameter Store or Terraform.
if kubectl get secret garighor-tls --namespace "$NAMESPACE" > /dev/null 2>&1; then
  echo "   already there"
else
  NODE_IP=$(kubectl get nodes --output jsonpath='{.items[0].status.addresses[0].address}')
  CERT_DIR=$(mktemp -d)

  openssl req -x509 -newkey rsa:2048 -noenc -days 365 \
    -subj "/CN=GariGhor" \
    -addext "subjectAltName=DNS:garighor,IP:$NODE_IP" \
    -keyout "$CERT_DIR/tls.key" \
    -out "$CERT_DIR/tls.crt" 2> /dev/null

  kubectl create secret tls garighor-tls --namespace "$NAMESPACE" \
    --cert="$CERT_DIR/tls.crt" \
    --key="$CERT_DIR/tls.key"

  rm -r "$CERT_DIR"
fi

echo "Done: 9 Secrets are ready in namespace $NAMESPACE"
