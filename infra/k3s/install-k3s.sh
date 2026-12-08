#!/usr/bin/env bash
# Installs single-node k3s. PROD runs it as EC2 user data, DEV runs it from the Vagrantfile.
set -euo pipefail

K3S_VERSION="v1.37.3+k3s1"

# Already installed: nothing to do
if systemctl is-active --quiet k3s; then
  echo "k3s is already running"
  exit 0
fi

# Install the pinned version with Secret encryption and a root-only kubeconfig
curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION="$K3S_VERSION" sh -s - server \
  --secrets-encryption \
  --write-kubeconfig-mode 0600

# Wait until the node is Ready (at most 5 minutes)
for i in $(seq 1 60); do
  if /usr/local/bin/k3s kubectl get nodes | grep -q " Ready"; then
    /usr/local/bin/k3s kubectl get nodes -o wide
    exit 0
  fi
  echo "Waiting for the node to be Ready ($i/60)"
  sleep 5
done

echo "The node is not Ready after 5 minutes" >&2
exit 1
