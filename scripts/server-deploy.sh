#!/usr/bin/env bash
# Deploy GariGhor on the PROD server with Helm (ADR 0003).
# scripts/deploy-prod.sh sends this script and create-secrets.sh through SSM Run Command.
# It runs on the server as root, so no SSH and no open admin port is needed.
#
# Usage: bash server-deploy.sh IMAGE_TAG CHART_VERSION
set -euo pipefail

IMAGE_TAG="$1"
CHART_VERSION="$2"

REGISTRY="072262450408.dkr.ecr.ap-south-1.amazonaws.com"
CHART="oci://$REGISTRY/trainee-30243-garighor-ecr-chart/garighor"
HELM_VERSION="v4.3.3"
HELM_SHA256="6cdf79e68da335e67f615c89c9ff090ff4733dbfef5ee8fd5f93ffbdd7460656"
WORK_DIR="$(dirname "$0")"

export PATH="/usr/local/bin:/usr/bin:/bin:/snap/bin"
export HOME="/root"
export KUBECONFIG="/etc/rancher/k3s/k3s.yaml"

echo "1. Installing the aws CLI and Helm if they are missing"
if ! command -v aws > /dev/null; then
  snap install aws-cli --classic
fi
if ! command -v helm > /dev/null; then
  curl -fsSL -o /tmp/helm.tar.gz "https://get.helm.sh/helm-$HELM_VERSION-linux-amd64.tar.gz"
  echo "$HELM_SHA256  /tmp/helm.tar.gz" | sha256sum --check
  tar -xzf /tmp/helm.tar.gz -C /tmp
  mv /tmp/linux-amd64/helm /usr/local/bin/helm
  rm -rf /tmp/helm.tar.gz /tmp/linux-amd64
fi

echo "2. Creating the Secrets from Parameter Store"
bash "$WORK_DIR/create-secrets.sh"

echo "3. Logging in to ECR with the server role"
ECR_PASSWORD=$(aws ecr get-login-password --region ap-south-1)
echo "$ECR_PASSWORD" | helm registry login "$REGISTRY" --username AWS --password-stdin
kubectl delete secret ecr-pull --namespace garighor --ignore-not-found
kubectl create secret docker-registry ecr-pull --namespace garighor \
  --docker-server="$REGISTRY" \
  --docker-username=AWS \
  --docker-password="$ECR_PASSWORD"

echo "4. Downloading chart version $CHART_VERSION from ECR"
rm -rf "$WORK_DIR/chart"
helm pull "$CHART" --version "$CHART_VERSION" --untar --untardir "$WORK_DIR/chart"

echo "5. Deploying image tag $IMAGE_TAG"
helm upgrade --install garighor "$WORK_DIR/chart/garighor" \
  --namespace garighor \
  --values "$WORK_DIR/chart/garighor/values-prod.yaml" \
  --set image.tag="$IMAGE_TAG" \
  --rollback-on-failure \
  --wait \
  --timeout 15m

echo "6. Result"
helm history garighor --namespace garighor --max 3
kubectl get pods --namespace garighor
