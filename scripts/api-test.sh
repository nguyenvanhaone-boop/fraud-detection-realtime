#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Each run owns an ephemeral database, separate from the demo volume.
POSTGRES_PASSWORD="$(openssl rand -hex 32)"
export POSTGRES_PASSWORD
compose=(docker compose -p "fraud-api-tests-$$" -f infra/compose.api-test.yaml)
cleanup() {
  result=$?
  trap - EXIT
  "${compose[@]}" down --remove-orphans || true
  exit "$result"
}
trap cleanup EXIT
"${compose[@]}" up --build --abort-on-container-exit --exit-code-from api-tests
