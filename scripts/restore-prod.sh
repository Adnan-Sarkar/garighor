#!/usr/bin/env bash
# Restore GariGhor databases through SSM Run Command.
# Usage: bash scripts/restore-prod.sh BACKUP_FOLDER INSTANCE_ID

set -euo pipefail

BACKUP_FOLDER="$1"
INSTANCE_ID="$2"
REGION="ap-south-1"
INPUT_FILE="ssm-restore-input.yaml"

trap 'rm -f "$INPUT_FILE"' EXIT

echo "1. Checking recovery inputs"

if [[ ! "$BACKUP_FOLDER" =~ ^postgres/[0-9]{4}-[0-9]{2}-[0-9]{2}/[0-9]{4}$ ]]; then
  echo "Invalid backup folder"
  exit 1
fi

if [[ ! "$INSTANCE_ID" =~ ^i-[0-9a-f]+$ ]]; then
  echo "Invalid instance ID"
  exit 1
fi

echo "   Backup: $BACKUP_FOLDER"
echo "   Server: $INSTANCE_ID"

echo "2. Sending the restore script through SSM Run Command"

{
  echo "DocumentName: AWS-RunShellScript"
  echo "InstanceIds:"
  echo "  - $INSTANCE_ID"
  echo "Comment: GariGhor PROD database restore"
  echo "Parameters:"
  echo "  executionTimeout:"
  echo "    - \"2700\""
  echo "  commands:"
  echo "    - |"
  echo "      mkdir -p /tmp/garighor-restore"
  echo "      cat > /tmp/garighor-restore/server-restore.sh <<'END_OF_FILE'"
  sed 's/^/      /' scripts/server-restore.sh
  echo "      END_OF_FILE"
  echo "      bash /tmp/garighor-restore/server-restore.sh $BACKUP_FOLDER"
} > "$INPUT_FILE"

COMMAND_ID=$(aws ssm send-command --region "$REGION" \
  --cli-input-yaml "file://$INPUT_FILE" \
  --query Command.CommandId --output text | tr -d '\r')

echo "   Command ID: $COMMAND_ID"

echo "3. Waiting for the restore to finish"

STATUS="Pending"

for ATTEMPT in $(seq 1 200); do
  sleep 15

  STATUS=$(aws ssm get-command-invocation --region "$REGION" \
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

echo "4. Output from the server"

aws ssm get-command-invocation --region "$REGION" \
  --command-id "$COMMAND_ID" \
  --instance-id "$INSTANCE_ID" \
  --query "[StandardOutputContent, StandardErrorContent]" \
  --output text

if [ "$STATUS" != "Success" ]; then
  echo "Restore did not complete successfully: $STATUS"
  echo "Check SSM command $COMMAND_ID before retrying."
  exit 1
fi

echo "Restore finished: $BACKUP_FOLDER"
