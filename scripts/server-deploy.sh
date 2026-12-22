#!/usr/bin/env bash
# Deploy GariGhor on the PROD server with Helm.
# Usage: bash server-deploy.sh IMAGE_TAG CHART_VERSION [normal|recovery]

set -euo pipefail

IMAGE_TAG="$1"
CHART_VERSION="$2"
MODE="${3:-normal}"

REGISTRY="072262450408.dkr.ecr.ap-south-1.amazonaws.com"
CHART="oci://$REGISTRY/trainee-30243-garighor-ecr-chart/garighor"
HELM_VERSION="v4.3.3"
HELM_SHA256="6cdf79e68da335e67f615c89c9ff090ff4733dbfef5ee8fd5f93ffbdd7460656"
WORK_DIR="$(dirname "$0")"
RECOVERY_MARKER="/var/lib/garighor-recovery-pending"

# kubelet ECR login helper from the Kubernetes cloud-provider-aws project, same minor version as k3s
ECR_PROVIDER_VERSION="v1.37.1"
ECR_PROVIDER_SHA256="f05b9d72cfd73782e75943d746172cbad5bc89a0e42b0cd98b784565f1bfe33e"
ECR_PROVIDER_URL="https://storage.googleapis.com/k8s-artifacts-prod/binaries/cloud-provider-aws/$ECR_PROVIDER_VERSION/linux/amd64/ecr-credential-provider-linux-amd64"
PROVIDER_DIR="/var/lib/rancher/credentialprovider"

export PATH="/usr/local/bin:/usr/bin:/bin:/snap/bin"
export HOME="/root"
export KUBECONFIG="/etc/rancher/k3s/k3s.yaml"

if [ "$MODE" != "normal" ] && [ "$MODE" != "recovery" ]; then
  echo "Invalid deployment mode"
  exit 1
fi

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

echo "2. Setting up the ECR login helper for the kubelet"

# k3s turns the helper on by itself when the program and config.yaml are in $PROVIDER_DIR.
# The kubelet then asks it for a fresh ECR login with the server role on every image pull,
# so there is no stored login that can expire (Incident #663699).
if echo "$ECR_PROVIDER_SHA256  $PROVIDER_DIR/bin/ecr-credential-provider" | sha256sum --check --status 2> /dev/null \
  && [ -f "$PROVIDER_DIR/config.yaml" ]; then
  echo "   already set up"
else
  mkdir -p "$PROVIDER_DIR/bin"

  curl -fsSL -o /tmp/ecr-credential-provider "$ECR_PROVIDER_URL"
  echo "$ECR_PROVIDER_SHA256  /tmp/ecr-credential-provider" | sha256sum --check
  install -m 0755 /tmp/ecr-credential-provider "$PROVIDER_DIR/bin/ecr-credential-provider"
  rm -f /tmp/ecr-credential-provider

  cat > "$PROVIDER_DIR/config.yaml" <<'END_OF_CONFIG'
apiVersion: kubelet.config.k8s.io/v1
kind: CredentialProviderConfig
providers:
  - name: ecr-credential-provider
    apiVersion: credentialprovider.kubelet.k8s.io/v1
    matchImages:
      - "*.dkr.ecr.*.amazonaws.com"
    defaultCacheDuration: "0"
END_OF_CONFIG

  # The kubelet reads the setting only when k3s starts. Running containers keep running.
  systemctl restart k3s

  NODE_READY="no"
  for i in $(seq 1 60); do
    NODES=$(kubectl get nodes --no-headers 2> /dev/null || true)
    if [[ "$NODES" == *" Ready "* ]]; then
      NODE_READY="yes"
      break
    fi
    echo "   waiting for the node to be Ready ($i/60)"
    sleep 5
  done

  if [ "$NODE_READY" != "yes" ]; then
    echo "The node is not Ready 5 minutes after the k3s restart"
    exit 1
  fi

  kubectl get nodes
  journalctl -u k3s --since "-5 min" --no-pager | grep "image credential provider" || true
fi

echo "3. Checking deployment safety"

kubectl get nodes > /dev/null

if [ -f "$RECOVERY_MARKER" ]; then
  echo "A recovery is already pending. Deployment refused."
  exit 1
fi

if [ "$MODE" = "recovery" ]; then
  EXISTING_NAMESPACE=$(kubectl get namespace garighor --ignore-not-found -o name)

  if [ -n "$EXISTING_NAMESPACE" ]; then
    echo "Recovery requires a fresh server without an existing GariGhor namespace."
    exit 1
  fi

  touch "$RECOVERY_MARKER"
fi

echo "4. Creating the Secrets from Parameter Store"

bash "$WORK_DIR/create-secrets.sh"

echo "5. Logging in to ECR with the server role to download the chart"

aws ecr get-login-password --region ap-south-1 \
  | helm registry login "$REGISTRY" --username AWS --password-stdin

# The old stored pull login is not used any more on PROD
kubectl delete secret ecr-pull --namespace garighor --ignore-not-found

echo "6. Downloading chart version $CHART_VERSION from ECR"

rm -rf "$WORK_DIR/chart"

helm pull "$CHART" --version "$CHART_VERSION" \
  --untar --untardir "$WORK_DIR/chart"

echo "7. Deploying image tag $IMAGE_TAG in $MODE mode"

if [ "$MODE" = "recovery" ]; then
  helm upgrade --install garighor "$WORK_DIR/chart/garighor" \
    --namespace garighor \
    --values "$WORK_DIR/chart/garighor/values-prod.yaml" \
    --set image.tag="$IMAGE_TAG" \
    --set replicas=0 \
    --set backup.enabled=false \
    --set monitoring.enabled=false \
    --rollback-on-failure \
    --wait \
    --timeout 15m
else
  # image-digests.yaml comes with this script: one digest per part, so only changed parts restart
  helm upgrade --install garighor "$WORK_DIR/chart/garighor" \
    --namespace garighor \
    --values "$WORK_DIR/chart/garighor/values-prod.yaml" \
    --values "$WORK_DIR/image-digests.yaml" \
    --set image.tag="$IMAGE_TAG" \
    --rollback-on-failure \
    --wait \
    --timeout 15m
fi

echo "8. Result"

helm history garighor --namespace garighor --max 3
kubectl get pods --namespace garighor

echo "9. Image digests running in PROD"

kubectl get pods --namespace garighor \
  --output "custom-columns=POD:.metadata.name,IMAGE:.status.containerStatuses[0].imageID"

if [ "$MODE" = "recovery" ]; then
  echo "Recovery environment ready. Applications and backups are disabled."
else
  # Healthy pods are not enough: check the site through the ingress as the gate uses it.
  echo "10. Smoke check"

  if ! bash "$WORK_DIR/smoke-check.sh"; then
    # A failed smoke check puts the previous release back at once, then fails the deploy
    echo "11. Smoke check failed: rolling back to the previous release"
    helm rollback garighor --namespace garighor --wait --timeout 15m
    helm history garighor --namespace garighor --max 3

    echo "12. Smoke check after the rollback"
    bash "$WORK_DIR/smoke-check.sh"

    echo "The previous release is back. This deploy is marked as failed."
    exit 1
  fi
fi
