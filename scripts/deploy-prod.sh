#!/usr/bin/env bash
# Deploy GariGhor to PROD through SSM Run Command (ADR 0003).
# It pushes the Helm chart to ECR if this version is not there yet, then sends
# scripts/server-deploy.sh and scripts/create-secrets.sh to the server and runs them.
#
# Needs: aws and helm, signed in to the project AWS account
# Usage, from the repo root: bash scripts/deploy-prod.sh IMAGE_TAG
# IMAGE_TAG is the full commit SHA that CI used to tag the images.
set -euo pipefail

IMAGE_TAG="$1"

REGISTRY="072262450408.dkr.ecr.ap-south-1.amazonaws.com"
CHART_REPOSITORY="trainee-30243-garighor-ecr-chart/garighor"
SERVER_NAME="trainee-30243-garighor-ec2-app-01"
INPUT_FILE="ssm-deploy-input.yaml"

# The chart version is the "version:" line in Chart.yaml
CHART_VERSION=$(grep "^version:" infra/helm/garighor/Chart.yaml | cut -d " " -f 2)

# Remove the temporary files when the script ends, also after an error
trap 'rm -f "$INPUT_FILE" garighor-*.tgz' EXIT

echo "1. Checking that every image with tag $IMAGE_TAG is in ECR"
for PART in users-api spaces-api sessions-api billing-api notifier-worker web postgres redis mailpit; do
  aws ecr describe-images --region ap-south-1 \
    --repository-name "trainee-30243-garighor-ecr-$PART" \
    --image-ids imageTag="$IMAGE_TAG" > /dev/null
  echo "   $PART: found"
done

echo "2. Pushing chart version $CHART_VERSION to ECR if it is not there yet"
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
  --query "Reservations[0].Instances[0].InstanceId" --output text | tr -d '\r')
if [ "$INSTANCE_ID" = "None" ]; then
  echo "The PROD server is not running. Start it first."
  exit 1
fi
echo "   $INSTANCE_ID"

echo "4. Sending the deploy to the server through SSM Run Command"
# The two scripts are written into the command as plain text, so the full deploy
# is readable in the SSM command history.
{
  echo "DocumentName: AWS-RunShellScript"
  echo "InstanceIds:"
  echo "  - $INSTANCE_ID"
  echo "Comment: GariGhor PROD deploy, image $IMAGE_TAG"
  echo "Parameters:"
  echo "  executionTimeout:"
  echo "    - \"1800\""
  echo "  commands:"
  echo "    - |"
  echo "      mkdir -p /tmp/garighor-deploy"
  echo "      cat > /tmp/garighor-deploy/create-secrets.sh <<'END_OF_FILE'"
  sed 's/^/      /' scripts/create-secrets.sh
  echo "      END_OF_FILE"
  echo "      cat > /tmp/garighor-deploy/server-deploy.sh <<'END_OF_FILE'"
  sed 's/^/      /' scripts/server-deploy.sh
  echo "      END_OF_FILE"
  echo "      bash /tmp/garighor-deploy/server-deploy.sh $IMAGE_TAG $CHART_VERSION"
} > "$INPUT_FILE"

COMMAND_ID=$(aws ssm send-command --region ap-south-1 \
  --cli-input-yaml "file://$INPUT_FILE" \
  --query Command.CommandId --output text | tr -d '\r')
echo "   command ID: $COMMAND_ID"

echo "5. Waiting for the deploy to finish (it can take up to 15 minutes)"
STATUS="Pending"
while [ "$STATUS" = "Pending" ] || [ "$STATUS" = "InProgress" ] || [ "$STATUS" = "Delayed" ]; do
  sleep 15
  STATUS=$(aws ssm get-command-invocation --region ap-south-1 \
    --command-id "$COMMAND_ID" --instance-id "$INSTANCE_ID" \
    --query Status --output text 2> /dev/null | tr -d '\r' || echo "Pending")
  echo "   $(date +%H:%M:%S) $STATUS"
done

echo "6. Output from the server"
aws ssm get-command-invocation --region ap-south-1 \
  --command-id "$COMMAND_ID" --instance-id "$INSTANCE_ID" \
  --query "[StandardOutputContent, StandardErrorContent]" --output text

if [ "$STATUS" != "Success" ]; then
  echo "Deploy failed with status $STATUS"
  exit 1
fi
echo "Deploy finished: image $IMAGE_TAG, chart $CHART_VERSION"
