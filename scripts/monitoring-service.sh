#!/usr/bin/env bash
# MLOPS-03 / DEC-024: Prometheus + Grafana next to the running API stack.
# MONITORING_STACK=demo (default when infra/.env.demo exists) reuses the exact
# demo-service.sh Compose files; MONITORING_STACK=api reuses api-service.sh.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
env_file=infra/.env.monitoring
action=${1:-help}
if [[ "$action" == init ]]; then
  if [[ -e "$env_file" ]]; then
    echo "$env_file already exists; preserving Grafana credentials."
    exit 0
  fi
  command -v openssl >/dev/null
  password="$(openssl rand -hex 24)"
  (umask 077; set -o noclobber; printf 'GRAFANA_ADMIN_USER=admin\nGRAFANA_ADMIN_PASSWORD=%s\nPROMETHEUS_PORT=9090\nGRAFANA_PORT=3300\n' \
    "$password" > "$env_file")
  echo "Created $env_file (mode 600). Grafana keeps the first password in its volume."
  exit 0
fi
case "$action" in
  up|down|ps|logs|config|check|reload) ;;
  *) echo 'Usage: monitoring-service.sh {init|up|down|ps|logs|config|check|reload}' >&2; exit 2 ;;
esac
[[ -f infra/.env.api ]] || { echo 'Run: bash scripts/api-service.sh init (or demo-service.sh init) first' >&2; exit 1; }
[[ -f "$env_file" ]] || { echo 'Run: bash scripts/monitoring-service.sh init' >&2; exit 1; }
stack=${MONITORING_STACK:-$([[ -f infra/.env.demo ]] && echo demo || echo api)}
case "$stack" in
  demo) compose=(docker compose --env-file infra/.env.api --env-file infra/.env.demo --env-file "$env_file"
                 -f infra/compose.api.yaml -f infra/compose.lightgbm.yaml -f infra/compose.demo.yaml) ;;
  api) compose=(docker compose --env-file infra/.env.api --env-file "$env_file" -f infra/compose.api.yaml) ;;
  *) echo 'MONITORING_STACK must be demo or api' >&2; exit 2 ;;
esac
compose+=(-f infra/compose.monitoring.yaml)
services=(prometheus node-exporter grafana)

setting() {  # Read KEY=value from the env file without sourcing it.
  local value
  value=$(grep -E "^$1=" "$env_file" | tail -n 1 | cut -d= -f2-)
  printf '%s' "${value:-$2}"
}
prometheus="http://127.0.0.1:$(setting PROMETHEUS_PORT 9090)"
grafana="http://127.0.0.1:$(setting GRAFANA_PORT 3300)"

case "$action" in
  config) "${compose[@]}" config --quiet ;;
  # --no-deps keeps the running fraud-api/postgres containers untouched.
  up) "${compose[@]}" up -d --no-deps --wait --wait-timeout 120 "${services[@]}"
      echo "Prometheus: $prometheus  Grafana: $grafana (credentials in $env_file)" ;;
  down) "${compose[@]}" stop "${services[@]}"; "${compose[@]}" rm -f "${services[@]}" ;;
  ps) "${compose[@]}" ps "${services[@]}" ;;
  logs) "${compose[@]}" logs --tail=60 "${services[@]}" ;;
  # Lifecycle API is disabled (DEC-024); SIGHUP reloads prometheus.yml in place.
  reload) "${compose[@]}" kill -s SIGHUP prometheus ;;
  check)
    command -v curl >/dev/null && command -v python3 >/dev/null
    curl -fsS "$prometheus/api/v1/targets?state=active" | python3 -c '
import json, sys
targets = json.load(sys.stdin)["data"]["activeTargets"]
health = {t["labels"]["job"]: t["health"] for t in targets}
print("targets:", health)
missing = [job for job in ("fraud-api", "node") if health.get(job) != "up"]
sys.exit(f"targets not up: {missing}" if missing else 0)'
    for query in fraud_api_model_info process_resident_memory_bytes node_memory_MemAvailable_bytes; do
      curl -fsS --get "$prometheus/api/v1/query" --data-urlencode "query=$query" | python3 -c '
import json, sys
result = json.load(sys.stdin)["data"]["result"]
name = sys.argv[1]
print(name, "series:", len(result))
sys.exit(f"no data for {name}" if not result else 0)' "$query"
    done
    curl -fsS "$grafana/api/health" >/dev/null
    # Credentials go through a here-string config, not the process list.
    curl -fsS -K - "$grafana/api/dashboards/uid/fraudshield-api" \
      <<< "user = \"$(setting GRAFANA_ADMIN_USER admin):$(setting GRAFANA_ADMIN_PASSWORD '')\"" | python3 -c '
import json, sys
dashboard = json.load(sys.stdin)["dashboard"]
print("grafana dashboard:", dashboard["title"], "panels:", len(dashboard["panels"]))'
    echo 'Monitoring check PASS' ;;
esac
