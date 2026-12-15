#!/usr/bin/env bash
# Deploy GariGhor to the DEV VM with Helm.
# Run by the CI job on the self-hosted runner inside the VM, from the repository root.
# Usage: bash scripts/deploy-dev.sh IMAGE_TAG

set -euo pipefail

IMAGE_TAG="$1"
REGISTRY="072262450408.dkr.ecr.ap-south-1.amazonaws.com"
NAMESPACE="garighor"

if [[ ! "$IMAGE_TAG" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Invalid image tag"
  exit 1
fi

echo "1. Checking that every image with tag $IMAGE_TAG is in ECR"

for PART in users-api spaces-api sessions-api billing-api notifier-worker web postgres redis mailpit grafana; do
  aws ecr describe-images --region ap-south-1 \
    --repository-name "trainee-30243-garighor-ecr-$PART" \
    --image-ids imageTag="$IMAGE_TAG" > /dev/null
  echo "   $PART: found"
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
