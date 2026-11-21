#!/usr/bin/env bash
# MLOPS-02 (DEC-023): manage the optional MLflow tracking server + registry.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
env_file=infra/.env.mlflow
if [[ "${1:-help}" == init ]]; then
  if [[ -e "$env_file" ]]; then
    echo 'infra/.env.mlflow already exists; preserving credentials.'
    exit 0
  fi
  command -v openssl >/dev/null
  password="$(openssl rand -hex 32)"
  (umask 077; set -o noclobber; printf 'MLFLOW_DB_PASSWORD=%s\nMLFLOW_PORT=5050\n' "$password" > "$env_file")
  echo 'Created infra/.env.mlflow (mode 600). Keep it with the mlflow-db volume.'
  exit 0
fi
case "${1:-help}" in
  up|down|restart|logs|ps|config|smoke|url) ;;
  *) echo 'Usage: mlflow-service.sh {init|up|down|restart|logs|ps|config|smoke|url}' >&2; exit 2 ;;
esac
[[ -f "$env_file" ]] || { echo 'Run: bash scripts/mlflow-service.sh init' >&2; exit 1; }
port="$(sed -n 's/^MLFLOW_PORT=//p' "$env_file" | tail -n 1)"
url="http://127.0.0.1:${port:-5050}"
compose=(docker compose --env-file "$env_file" -f infra/compose.mlflow.yaml)
case "$1" in
  up) "${compose[@]}" up --build -d --wait --wait-timeout 240 ;;
  down) "${compose[@]}" down ;;
  restart) "${compose[@]}" restart mlflow ;;
  logs) "${compose[@]}" logs --tail=100 ;;
  ps) "${compose[@]}" ps ;;
  config) "${compose[@]}" config --quiet ;;
  url) echo "$url" ;;
  smoke)
    curl -fsS "$url/health" >/dev/null
    echo "health: OK ($url)"
    python3 - "$url" <<'PY'
import json
import sys
import urllib.error
import urllib.request

url = sys.argv[1]
try:
    with urllib.request.urlopen(
        f"{url}/api/2.0/mlflow/model-versions/search?filter=name%3D%27lightgbm_v1%27",
        timeout=5,
    ) as response:
        versions = json.load(response).get("model_versions", [])
except urllib.error.HTTPError as error:
    sys.exit(f"registry query failed: HTTP {error.code}")
if not versions:
    print("lightgbm_v1: not registered yet (run ml/scripts/log_mlflow_runs.py)")
for item in sorted(versions, key=lambda v: int(v["version"])):
    tags = {tag["key"]: tag["value"] for tag in item.get("tags", [])}
    print(
        f"lightgbm_v1 v{item['version']}: status={item.get('status')} "
        f"run={item.get('run_id', '')[:12]} model_sha256={tags.get('model_sha256', '?')[:16]}"
    )
PY
    ;;
esac
