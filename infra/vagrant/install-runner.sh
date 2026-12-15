#!/usr/bin/env bash
# Installs the GitHub Actions runner in the DEV VM, so the pipeline can deploy to DEV.
# Run inside the VM as the vagrant user: bash install-runner.sh REGISTRATION_TOKEN
# The token comes from GitHub: Settings > Actions > Runners > New self-hosted runner (valid 1 hour).

set -euo pipefail

TOKEN="$1"
REPOSITORY_URL="https://github.com/Adnan-Sarkar/garighor"
RUNNER_VERSION="2.339.0"
RUNNER_SHA256="f0838d46be1acab720e7d01fdb60ff7b3b5b6c763c3de9d045aadfcbbb4a1599"
HELM_VERSION="v4.3.3"
HELM_SHA256="6cdf79e68da335e67f615c89c9ff090ff4733dbfef5ee8fd5f93ffbdd7460656"
RUNNER_DIR="$HOME/actions-runner"

echo "1. Installing the aws CLI and Helm if they are missing"

if ! command -v aws > /dev/null; then
  sudo snap install aws-cli --classic
fi

if ! command -v helm > /dev/null; then
  curl -fsSL -o /tmp/helm.tar.gz "https://get.helm.sh/helm-$HELM_VERSION-linux-amd64.tar.gz"
  echo "$HELM_SHA256  /tmp/helm.tar.gz" | sha256sum --check
  tar -xzf /tmp/helm.tar.gz -C /tmp
  sudo mv /tmp/linux-amd64/helm /usr/local/bin/helm
  rm -rf /tmp/helm.tar.gz /tmp/linux-amd64
fi

echo "2. Giving the vagrant user its own copy of the k3s kubeconfig"

mkdir -p "$HOME/.kube"
sudo cp /etc/rancher/k3s/k3s.yaml "$HOME/.kube/config"
sudo chown "$(id -u):$(id -g)" "$HOME/.kube/config"
chmod 600 "$HOME/.kube/config"
KUBECONFIG="$HOME/.kube/config" kubectl get nodes

echo "3. Downloading runner $RUNNER_VERSION"

mkdir -p "$RUNNER_DIR"
cd "$RUNNER_DIR"
curl -fsSL -o runner.tar.gz "https://github.com/actions/runner/releases/download/v$RUNNER_VERSION/actions-runner-linux-x64-$RUNNER_VERSION.tar.gz"
echo "$RUNNER_SHA256  runner.tar.gz" | sha256sum --check
tar -xzf runner.tar.gz
rm runner.tar.gz
sudo ./bin/installdependencies.sh

echo "4. Registering the runner with the label garighor-dev"

./config.sh --unattended --replace \
  --url "$REPOSITORY_URL" \
  --token "$TOKEN" \
  --name garighor-dev \
  --labels garighor-dev

# k3s kubectl reads /etc/rancher/k3s/k3s.yaml (root only) unless KUBECONFIG is set; the runner loads .env into every job
echo "KUBECONFIG=$HOME/.kube/config" >> .env

echo "5. Starting the runner as a service"

sudo ./svc.sh install "$(whoami)"
sudo ./svc.sh start
sudo ./svc.sh status
