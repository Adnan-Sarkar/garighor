#!/usr/bin/env bash
# Deploy GariGhor to the DEV VM with Helm.
# Run by the CI job on the self-hosted runner inside the VM, from the repository root.
# Usage: bash scripts/deploy-dev.sh IMAGE_TAG

set -euo pipefail

IMAGE_TAG="$1"
REGISTRY="072262450408.dkr.ecr.ap-south-1.amazonaws.com"
NAMESPACE="garighor"
DIGEST_FILE="image-digests.yaml"

if [[ ! "$IMAGE_TAG" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Invalid image tag"
  exit 1
fi

trap 'rm -f "$DIGEST_FILE"' EXIT

echo "1. Finding the digest of every image with tag $IMAGE_TAG in ECR"

# Helm deploys each part by digest, so parts whose image did not change keep running
echo "image:" > "$DIGEST_FILE"
echo "  digests:" >> "$DIGEST_FILE"

for PART in users-api spaces-api sessions-api billing-api notifier-worker web postgres redis mailpit grafana; do
  DIGEST=$(aws ecr describe-images --region ap-south-1 \
    --repository-name "trainee-30243-garighor-ecr-$PART" \
    --image-ids imageTag="$IMAGE_TAG" \
    --query "imageDetails[0].imageDigest" --output text)

  if [[ ! "$DIGEST" =~ ^sha256:[0-9a-f]{64}$ ]]; then
    echo "   $PART: no image with tag $IMAGE_TAG"
    exit 1
  fi

  echo "    $PART: \"$DIGEST\"" >> "$DIGEST_FILE"
  echo "   $PART: $DIGEST"
done

echo "2. Creating the Secrets from the DEV parameters"

bash scripts/create-secrets.sh /trainee-30243/garighor/dev

echo "3. Refreshing the ECR pull Secret"

ECR_PASSWORD=$(aws ecr get-login-password --region ap-south-1)

kubectl delete secret ecr-pull --namespace "$NAMESPACE" --ignore-not-found

kubectl create secret docker-registry ecr-pull --namespace "$NAMESPACE" \
  --docker-server="$REGISTRY" \
  --docker-username=AWS \
  --docker-password="$ECR_PASSWORD"

unset ECR_PASSWORD

echo "4. Deploying image tag $IMAGE_TAG"

helm upgrade --install garighor infra/helm/garighor \
  --namespace "$NAMESPACE" \
  --values infra/helm/garighor/values-dev.yaml \
  --values "$DIGEST_FILE" \
  --set image.tag="$IMAGE_TAG" \
  --rollback-on-failure \
  --wait \
  --timeout 15m

echo "5. Result"

helm history garighor --namespace "$NAMESPACE" --max 3
kubectl get pods --namespace "$NAMESPACE"

echo "6. Image digests running in DEV"

kubectl get pods --namespace "$NAMESPACE" \
  --output "custom-columns=POD:.metadata.name,IMAGE:.status.containerStatuses[0].imageID"

echo "DEV deploy finished: image $IMAGE_TAG"
