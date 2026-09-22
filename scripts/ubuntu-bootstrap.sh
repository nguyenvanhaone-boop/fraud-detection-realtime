#!/usr/bin/env bash
set -euo pipefail

# Host packages only. Application dependencies are installed inside Docker.
if [[ "$(uname -s)" != Linux || ! -r /etc/os-release ]]; then
  echo 'Run this script inside the Ubuntu 24.04 VM, not on macOS.' >&2
  exit 1
fi
. /etc/os-release
if [[ "${ID:-}:${VERSION_ID:-}" != ubuntu:24.04 ]]; then
  echo 'This script requires Ubuntu 24.04.' >&2
  exit 1
fi
if grep -qi microsoft /proc/sys/kernel/osrelease; then
  echo 'For WSL, use Docker Desktop integration instead of this VM bootstrap.' >&2
  exit 1
fi
if [[ "${EUID}" -ne 0 ]]; then
  echo 'Run: sudo bash scripts/ubuntu-bootstrap.sh' >&2
  exit 1
fi

# Do not replace another Docker distribution or a partial installation.
install_docker=true
if command -v docker >/dev/null 2>&1; then
  if ! docker compose version; then
    echo 'Existing Docker lacks Compose v2. Complete its installation before retrying.' >&2
    exit 1
  fi
  install_docker=false
else
  for package in docker-ce docker-ce-cli containerd.io podman-docker; do
    status="$(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true)"
    if [[ "$status" == 'install ok installed' ]]; then
      echo "Existing $package found. Complete that installation before retrying." >&2
      exit 1
    fi
  done
fi

apt-get update
apt-get install -y git curl ca-certificates openssh-server
if [[ "$install_docker" == true ]]; then
  # Ubuntu Noble supplies both packages; do not mix these with Docker CE.
  apt-get install -y docker.io docker-compose-v2
fi
systemctl enable --now docker
systemctl enable --now ssh
docker info --format 'Docker server: {{.ServerVersion}}'
docker compose version
git --version
printf '\nReady. Keep using your regular user; prefix Docker scripts with sudo if needed.\n'
printf 'Next: sudo bash scripts/linux-check.sh deploy\n'
