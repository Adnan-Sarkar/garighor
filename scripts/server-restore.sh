#!/usr/bin/env bash
# Restore PostgreSQL databases after a fresh PROD rebuild.
# Usage: bash server-restore.sh BACKUP_FOLDER

set -euo pipefail

BACKUP_FOLDER="$1"
BUCKET="trainee-30243-garighor-s3-backup"
REGION="ap-south-1"
NAMESPACE="garighor"

DATABASES="users_db spaces_db sessions_db billing_db"
SERVICES="web users-api spaces-api sessions-api billing-api notifier-worker"

RECOVERY_MARKER="/var/lib/garighor-recovery-pending"
CHART_DIR="/tmp/garighor-deploy/chart/garighor"

export PATH="/usr/local/bin:/usr/bin:/bin:/snap/bin"
export HOME="/root"
export KUBECONFIG="/etc/rancher/k3s/k3s.yaml"

if [[ ! "$BACKUP_FOLDER" =~ ^postgres/[0-9]{4}-[0-9]{2}-[0-9]{2}/[0-9]{4}$ ]]; then
  echo "Invalid backup folder"
  exit 1
fi

echo "1. Checking recovery mode"

if [ ! -f "$RECOVERY_MARKER" ]; then
  echo "Restore refused: server is not prepared for recovery."
  exit 1
fi

if [ ! -f "$CHART_DIR/Chart.yaml" ]; then
  echo "Restore refused: the prepared Helm chart is missing."
  exit 1
fi

for SERVICE in $SERVICES; do
  REPLICAS=$(kubectl get deployment "$SERVICE" -n "$NAMESPACE" \
    -o jsonpath='{.spec.replicas}')

  PODS=$(kubectl get pods -n "$NAMESPACE" \
    -l "app.kubernetes.io/name=$SERVICE" -o name)

  if [ "$REPLICAS" != "0" ] || [ -n "$PODS" ]; then
    echo "Restore refused: $SERVICE is not stopped."
    exit 1
  fi
done

BACKUP_JOB=$(kubectl get cronjob backup -n "$NAMESPACE" \
  --ignore-not-found -o name)

if [ -n "$BACKUP_JOB" ]; then
  echo "Restore refused: backup CronJob exists."
  exit 1
fi

echo "2. Checking that all four databases are empty"

for DB in $DATABASES; do
  TABLES=$(kubectl exec -n "$NAMESPACE" postgres-0 -- \
    psql -X -v ON_ERROR_STOP=1 -U postgres -d "$DB" -Atc \
    "SELECT count(*) FROM pg_tables WHERE schemaname NOT IN ('pg_catalog', 'information_schema');")

  if [ "$TABLES" != "0" ]; then
    echo "Restore refused: $DB already contains tables."
    exit 1
  fi

  echo "   $DB: empty"
done

echo "3. Checking Redis"

REDIS_KEYS=$(kubectl exec -n "$NAMESPACE" redis-0 -- \
  sh -c 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli DBSIZE')

if [ "$REDIS_KEYS" != "0" ]; then
  echo "Restore refused: Redis is not empty."
  exit 1
fi

echo "   Redis: empty"

WORK_DIR=$(mktemp -d)
chmod 700 "$WORK_DIR"

trap 'rm -rf "$WORK_DIR"' EXIT

echo "4. Downloading and validating backups"
echo "   Backup folder: $BACKUP_FOLDER"

for DB in $DATABASES; do
  aws s3 cp \
    "s3://$BUCKET/$BACKUP_FOLDER/$DB.dump" \
    "$WORK_DIR/$DB.dump" \
    --region "$REGION" \
    --only-show-errors

  test -s "$WORK_DIR/$DB.dump"

  kubectl exec -i -n "$NAMESPACE" postgres-0 -- \
    pg_restore --file=/dev/null < "$WORK_DIR/$DB.dump"

  echo "   $DB: backup validated"
done

echo "5. Restoring the four databases"

START_TIME=$(date +%s)

for DB in $DATABASES; do
  kubectl exec -i -n "$NAMESPACE" postgres-0 -- \
    pg_restore \
      --username postgres \
      --dbname "$DB" \
      --exit-on-error \
      --single-transaction < "$WORK_DIR/$DB.dump"

  echo "   $DB: restored successfully"
done

echo "6. Checking restored row counts"

for ENTRY in users_db:users spaces_db:site sessions_db:visits billing_db:invoices billing_db:tariff; do
  DB="${ENTRY%:*}"
  TABLE="${ENTRY#*:}"

  COUNT=$(kubectl exec -n "$NAMESPACE" postgres-0 -- \
    psql -X -v ON_ERROR_STOP=1 -U postgres -d "$DB" -Atc \
    "SELECT count(*) FROM public.$TABLE;")

  echo "   $DB.$TABLE: $COUNT"
done

END_TIME=$(date +%s)

echo "   Database restore and verification: $((END_TIME - START_TIME)) seconds"

echo "7. Starting application services and enabling backups"

IMAGE=$(kubectl get statefulset postgres -n "$NAMESPACE" \
  -o jsonpath='{.spec.template.spec.containers[0].image}')

IMAGE_TAG="${IMAGE##*:}"

helm upgrade garighor "$CHART_DIR" \
  --namespace "$NAMESPACE" \
  --values "$CHART_DIR/values-prod.yaml" \
  --set image.tag="$IMAGE_TAG" \
  --rollback-on-failure \
  --wait \
  --timeout 15m

echo "8. Recovery result"

kubectl get pods -n "$NAMESPACE"
kubectl get cronjob backup -n "$NAMESPACE"

rm "$RECOVERY_MARKER"

echo "Restore completed successfully: $BACKUP_FOLDER"
