#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mode="${1:-dev}"
case "$mode" in dev|deploy) ;; *) echo 'Usage: linux-check.sh [dev|deploy]' >&2; exit 2 ;; esac
failures=0
check() {
  local label="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    printf 'OK   %s\n' "$label"
  else
    printf 'FAIL %s\n' "$label"
    failures=$((failures + 1))
  fi
}
printf 'Host: %s / %s; mode: %s\n' "$(uname -s)" "$(uname -m)" "$mode"
if [[ "$mode" == deploy ]]; then
  check 'Linux host' test "$(uname -s)" = Linux
  if [[ -r /etc/os-release ]]; then
    . /etc/os-release
    check 'Ubuntu 24.04 deployment target' test "${ID:-}:${VERSION_ID:-}" = ubuntu:24.04
  else
    echo 'FAIL missing /etc/os-release'; failures=$((failures + 1))
  fi
fi
check 'Git' git --version
check 'Docker CLI' docker --version
check 'Docker engine (or permission to access socket)' docker info
check 'Docker Compose plugin' docker compose version
check 'Web Compose configuration' docker compose -f infra/compose.web.yaml config --quiet
if [[ "$mode" == dev ]]; then
  check 'Node >=22.13' node -e 'const [a,b]=process.versions.node.split(".").map(Number); process.exit(a>22 || a===22 && b>=13 ? 0 : 1)'
  check 'Frontend dependency tree' npm ls --depth=0
  check 'Python 3.12 project venv' .venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3,12) else 1)'
  check 'Python dependency consistency' .venv/bin/python -m pip check
  check 'Baseline libraries' .venv/bin/python -c 'import numpy,pandas,sklearn,matplotlib,pytest'
fi
printf 'Failed checks: %d. This checks prerequisites, not the complete MLOps stack.\n' "$failures"
(( failures == 0 ))
