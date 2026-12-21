#!/usr/bin/env bash
# Deploy GariGhor to PROD through SSM Run Command (ADR 0003).
# Usage: bash scripts/deploy-prod.sh IMAGE_TAG [normal|recovery]

set -euo pipefail

IMAGE_TAG="$1"
MODE="${2:-normal}"

REGISTRY="072262450408.dkr.ecr.ap-south-1.amazonaws.com"
CHART_REPOSITORY="trainee-30243-garighor-ecr-chart/garighor"
SERVER_NAME="trainee-30243-garighor-ec2-app-01"
INPUT_FILE="ssm-deploy-input.yaml"
DIGEST_FILE="image-digests.yaml"

if [[ ! "$IMAGE_TAG" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Invalid image tag"
  exit 1
fi

if [ "$MODE" != "normal" ] && [ "$MODE" != "recovery" ]; then
  echo "Invalid deployment mode"
  exit 1
fi

CHART_VERSION=$(grep "^version:" infra/helm/garighor/Chart.yaml | cut -d " " -f 2)

trap 'rm -f "$INPUT_FILE" "$DIGEST_FILE" garighor-*.tgz' EXIT

echo "Deployment mode: $MODE"

echo "1. Finding the digest of every image with tag $IMAGE_TAG in ECR"

# Helm deploys each part by digest, so parts whose image did not change keep running
echo "image:" > "$DIGEST_FILE"
echo "  digests:" >> "$DIGEST_FILE"

for PART in users-api spaces-api sessions-api billing-api notifier-worker web postgres redis mailpit grafana; do
  DIGEST=$(aws ecr describe-images --region ap-south-1 \
    --repository-name "trainee-30243-garighor-ecr-$PART" \
    --image-ids imageTag="$IMAGE_TAG" \
    --query "imageDetails[0].imageDigest" --output text | tr -d '\r')

  if [[ ! "$DIGEST" =~ ^sha256:[0-9a-f]{64}$ ]]; then
    echo "   $PART: no image with tag $IMAGE_TAG"
    exit 1
  fi

  echo "    $PART: \"$DIGEST\"" >> "$DIGEST_FILE"
  echo "   $PART: $DIGEST"
done

echo "2. Checking chart version $CHART_VERSION in ECR"

if aws ecr describe-images --region ap-south-1 \
  --repository-name "$CHART_REPOSITORY" \
  --image-ids imageTag="$CHART_VERSION" > /dev/null 2>&1; then
  echo "   chart $CHART_VERSION is already in ECR"
else
  aws ecr get-login-password --region ap-south-1 | tr -d '\r' \
    | helm registry login "$REGISTRY" --username AWS --password-stdin
  helm package infra/helm/garighor
  helm push "garighor-$CHART_VERSION.tgz" "oci://$REGISTRY/trainee-30243-garighor-ecr-chart"
fi

echo "3. Finding the running PROD server"

INSTANCE_ID=$(aws ec2 describe-instances --region ap-south-1 \
  --filters "Name=tag:Name,Values=$SERVER_NAME" "Name=instance-state-name,Values=running" \
  --query "Reservations[].Instances[].InstanceId" --output text | tr -d '\r')

if [[ ! "$INSTANCE_ID" =~ ^i-[0-9a-f]+$ ]]; then
  echo "Expected exactly one running PROD server"
  exit 1
fi

echo "   $INSTANCE_ID"

echo "4. Sending the deploy to the server through SSM Run Command"

{
  echo "DocumentName: AWS-RunShellScript"
  echo "InstanceIds:"
  echo "  - $INSTANCE_ID"
  echo "Comment: GariGhor PROD deploy, mode $MODE, image $IMAGE_TAG"
  echo "Parameters:"
  echo "  executionTimeout:"
  echo "    - \"3600\""
  echo "  commands:"
  echo "    - |"
  echo "      mkdir -p /tmp/garighor-deploy"
  echo "      cat > /tmp/garighor-deploy/create-secrets.sh <<'END_OF_FILE'"
  sed 's/^/      /' scripts/create-secrets.sh
  echo "      END_OF_FILE"
  echo "      cat > /tmp/garighor-deploy/server-deploy.sh <<'END_OF_FILE'"
  sed 's/^/      /' scripts/server-deploy.sh
  echo "      END_OF_FILE"
  echo "      cat > /tmp/garighor-deploy/smoke-check.sh <<'END_OF_FILE'"
  sed 's/^/      /' scripts/smoke-check.sh
  echo "      END_OF_FILE"
  echo "      cat > /tmp/garighor-deploy/image-digests.yaml <<'END_OF_FILE'"
  sed 's/^/      /' "$DIGEST_FILE"
  echo "      END_OF_FILE"
  echo "      bash /tmp/garighor-deploy/server-deploy.sh $IMAGE_TAG $CHART_VERSION $MODE"
} > "$INPUT_FILE"

COMMAND_ID=$(aws ssm send-command --region ap-south-1 \
  --cli-input-yaml "file://$INPUT_FILE" \
  --query Command.CommandId --output text | tr -d '\r')

echo "   Command ID: $COMMAND_ID"

echo "5. Waiting for the deploy to finish"

STATUS="Pending"

for _ in $(seq 1 250); do
  sleep 15

  STATUS=$(aws ssm get-command-invocation --region ap-south-1 \
    --command-id "$COMMAND_ID" \
    --instance-id "$INSTANCE_ID" \
    --query Status --output text 2> /dev/null | tr -d '\r' || echo "Pending")

  echo "   $(TZ=Asia/Dhaka date '+%I:%M:%S %p') $STATUS"

  case "$STATUS" in
    Pending|InProgress|Delayed|Cancelling)
      ;;
    *)
      break
      ;;
  esac
done

echo "6. Output from the server"

aws ssm get-command-invocation --region ap-south-1 \
  --command-id "$COMMAND_ID" --instance-id "$INSTANCE_ID" \
  --query "[StandardOutputContent, StandardErrorContent]" --output text

if [ "$STATUS" != "Success" ]; then
  echo "Deploy failed with status $STATUS"
  echo "Check SSM command $COMMAND_ID before retrying."
  exit 1
fi

if [ -n "${GITHUB_OUTPUT:-}" ]; then
  echo "instance_id=$INSTANCE_ID" >> "$GITHUB_OUTPUT"
fi

if [ "$MODE" = "normal" ] && [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  echo "- Smoke check through the ingress: passed" >> "$GITHUB_STEP_SUMMARY"
fi

echo "Deploy finished: image $IMAGE_TAG, chart $CHART_VERSION, mode $MODE"
