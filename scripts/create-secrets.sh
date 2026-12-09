#!/usr/bin/env bash
# Create the GariGhor Kubernetes Secrets from SSM Parameter Store (ADR 0005).
# Run it before helm install or helm upgrade. It is safe to run again.
#
# Needs: aws (allowed to read /trainee-30243/garighor/*) and kubectl (pointing at the cluster)
# Usage: bash scripts/create-secrets.sh
set -euo pipefail

NAMESPACE="garighor"
PARAMETER_PATH="/trainee-30243/garighor"

# Read one value from Parameter Store and decrypt it.
# MSYS_NO_PATHCONV=1 stops Git Bash on Windows from turning "/trainee-30243/..." into a
# Windows path. It is set for aws only, because kubectl still needs that conversion to
# find KUBECONFIG. On Linux it does nothing.
# tr removes the extra "\r" that aws.exe adds on Windows.
read_parameter() {
  MSYS_NO_PATHCONV=1 aws ssm get-parameter --region ap-south-1 --name "$PARAMETER_PATH/$1" \
    --with-decryption --query Parameter.Value --output text | tr -d '\r'
}

echo "1. Reading the values from Parameter Store"
POSTGRES_PASSWORD=$(read_parameter postgres-password)
USERS_DB_PASSWORD=$(read_parameter users-db-password)
SPACES_DB_PASSWORD=$(read_parameter spaces-db-password)
SESSIONS_DB_PASSWORD=$(read_parameter sessions-db-password)
BILLING_DB_PASSWORD=$(read_parameter billing-db-password)
REDIS_PASSWORD=$(read_parameter redis-password)
JWT_SECRET=$(read_parameter jwt-secret)
OWNER_USERNAME=$(read_parameter owner-username)
OWNER_PASSWORD=$(read_parameter owner-password)

echo "2. Creating the namespace if it does not exist"
if ! kubectl get namespace "$NAMESPACE" > /dev/null 2>&1; then
  kubectl create namespace "$NAMESPACE"
fi

echo "3. Removing the old Secrets, if there are any"
kubectl delete secret postgres redis users-api spaces-api sessions-api billing-api notifier-worker \
  --namespace "$NAMESPACE" --ignore-not-found

echo "4. Creating one Secret per part, each with only the values that part uses"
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

echo "Done: 7 Secrets are ready in namespace $NAMESPACE"
