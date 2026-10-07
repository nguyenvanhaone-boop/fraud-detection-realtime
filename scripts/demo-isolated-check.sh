#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Use the deployed images but fresh containers and an ephemeral database.
project="fraud-isolated-$$"
override=$(mktemp "$PWD/infra/.isolated-XXXXXX.yaml")
export POSTGRES_PASSWORD="$(openssl rand -hex 32)"
export API_PORT=${ISOLATED_API_PORT:-18000}
export DEMO_REVIEW_THRESHOLD=0.0011758743211919232
export DEMO_BLOCK_THRESHOLD=0.5
compose=(docker compose -p "$project" -f infra/compose.api.yaml
  -f infra/compose.lightgbm.yaml -f infra/compose.demo.yaml -f "$override")
cleanup() {
  result=$?
  trap - EXIT
  "${compose[@]}" down --remove-orphans || true
  rm -f "$override"
  exit "$result"
}
trap cleanup EXIT
cat > "$override" <<'YAML'
services:
  postgres:
    volumes:
      - type: tmpfs
        target: /var/lib/postgresql/data
  fraud-api:
    image: fraud-api-fraud-api:latest
    environment:
      DECISION_POLICY: ${ISOLATED_POLICY:-demo}
      SCORING_MODEL: ${ISOLATED_MODEL:-lightgbm}
YAML
"${compose[@]}" config --quiet
"${compose[@]}" up --no-build -d --wait --wait-timeout 120
"${compose[@]}" exec -T fraud-api python - < scripts/demo-acceptance.py

fingerprint() {
  "${compose[@]}" exec -T postgres psql -U fraud -d fraud -Atc \
    "SELECT count(*),md5(string_agg(row_to_json(t)::text, chr(10) ORDER BY transaction_id)) FROM transactions t;
     SELECT count(*),md5(string_agg(row_to_json(t)::text, chr(10) ORDER BY transaction_id)) FROM analyst_feedback t;
     SELECT count(*),md5(string_agg(row_to_json(t)::text, chr(10) ORDER BY id)) FROM audit_logs t;"
}
before=$(fingerprint)
export ISOLATED_POLICY=disabled ISOLATED_MODEL=baseline
"${compose[@]}" up --no-build -d --wait --wait-timeout 120
"${compose[@]}" exec -T fraud-api python - <<'PY'
import json
from urllib.request import urlopen
with urlopen('http://127.0.0.1:8000/health/ready', timeout=5) as response:
    assert json.load(response)['model_version'] == 'paysim-logistic-baseline-v1'
PY
[[ "$before" == "$(fingerprint)" ]]
export ISOLATED_POLICY=demo ISOLATED_MODEL=lightgbm
"${compose[@]}" up --no-build -d --wait --wait-timeout 120
"${compose[@]}" exec -T fraud-api python - <<'PY'
import json
from urllib.request import urlopen
with urlopen('http://127.0.0.1:8000/health/ready', timeout=5) as response:
    assert json.load(response)['model_version'] == 'paysim-lightgbm-v1'
PY
[[ "$before" == "$(fingerprint)" ]]
printf 'Fresh database acceptance and baseline/LightGBM switch preserve all records: PASS\n'
