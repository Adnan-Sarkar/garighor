#!/usr/bin/env bash
# Restore PostgreSQL databases after a fresh PROD rebuild.
# Usage: bash server-restore.sh BACKUP_FOLDER

set -euo pipefail

BACKUP_FOLDER="$1"
BUCKET="trainee-30243-garighor-s3-backup"
REGION="ap-south-1"
NAMESPACE="garighor"

DATABASES="users_db spaces_db sessions_db billing_db"
SERVICES="users-api spaces-api billing-api sessions-api notifier-worker web"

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

STARTUP_STARTED=false

cleanup() {
  RESULT=$?
  trap - EXIT

  if [ "$RESULT" -ne 0 ] && [ "$STARTUP_STARTED" = true ]; then
    echo "Recovery failed. Stopping applications and disabling backups."

    kubectl delete cronjob backup -n "$NAMESPACE" \
      --ignore-not-found || echo "Warning: backup cleanup failed."

    kubectl scale deployment $SERVICES \
      --replicas=0 -n "$NAMESPACE" || echo "Warning: application cleanup failed."
  fi

  rm -rf "$WORK_DIR"
  exit "$RESULT"
}

trap cleanup EXIT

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

echo "7. Starting application services sequentially"

STARTUP_STARTED=true
START_TIME=$(date +%s)

for REPLICAS in 1 2; do
  for SERVICE in $SERVICES; do
    echo "   Scaling $SERVICE to $REPLICAS replica(s)"

    kubectl scale deployment "$SERVICE" \
      --replicas="$REPLICAS" -n "$NAMESPACE"

    kubectl rollout status deployment/"$SERVICE" \
      -n "$NAMESPACE" --timeout=120s
  done
done

END_TIME=$(date +%s)

echo "   Sequential startup: $((END_TIME - START_TIME)) seconds"

echo "Checking all application services before enabling backups"

for SERVICE in $SERVICES; do
  READY=$(kubectl get deployment "$SERVICE" -n "$NAMESPACE" \
    -o jsonpath='{.status.readyReplicas}')

  if [ "$READY" != "2" ]; then
    echo "Recovery failed: $SERVICE does not have two ready replicas."
    exit 1
  fi
done

for SERVICE in postgres redis mailpit; do
  READY=$(kubectl get statefulset "$SERVICE" -n "$NAMESPACE" \
    -o jsonpath='{.status.readyReplicas}')

  if [ "$READY" != "1" ]; then
    echo "Recovery failed: $SERVICE is not ready."
    exit 1
  fi
done

echo "PASS: All application and database services are ready"

echo "8. Applying normal PROD configuration and enabling backups"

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

echo "9. Recovery result"

kubectl get deployments,statefulsets -n "$NAMESPACE"
kubectl get pods -n "$NAMESPACE"
kubectl get cronjob backup -n "$NAMESPACE"

rm "$RECOVERY_MARKER"

echo "Restore completed successfully: $BACKUP_FOLDER"
