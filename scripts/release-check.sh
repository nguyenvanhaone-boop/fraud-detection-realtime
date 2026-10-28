#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[[ -f ml/artifacts/lightgbm_v1.json && -f ml/artifacts/lightgbm_v1.txt ]]
project="fraud-release-$$"
report_dir="$PWD/outputs/$project"
mkdir -p "$report_dir"
override=$(mktemp "$PWD/infra/.release-XXXXXX.yaml")
export POSTGRES_PASSWORD="$(openssl rand -hex 32)"
export API_PORT=18000 WEB_PORT=13000 PUBLIC_API_URL=http://127.0.0.1:18000
export DEMO_REVIEW_THRESHOLD=0.0011758743211919232 DEMO_BLOCK_THRESHOLD=0.5
compose=(docker compose -p "$project" -f infra/compose.api.yaml -f infra/compose.lightgbm.yaml
  -f infra/compose.demo.yaml -f infra/compose.web.yaml -f "$override")
monitor_pid=""
cleanup() {
  result=$?
  trap - EXIT
  if [[ -n "$monitor_pid" ]]; then kill "$monitor_pid" 2>/dev/null || true; wait "$monitor_pid" 2>/dev/null || true; fi
  "${compose[@]}" logs --no-color --tail=80 > "$report_dir/services.log" 2>&1 || true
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
    environment:
      FRAUD_ISOLATED_CHECK: "1"
YAML
"${compose[@]}" config --quiet
"${compose[@]}" build
"${compose[@]}" up -d --wait --wait-timeout 180
uname -a > "$report_dir/environment.txt"
docker version --format '{{.Server.Version}}' >> "$report_dir/environment.txt"
docker compose version >> "$report_dir/environment.txt"
"${compose[@]}" exec -T fraud-api python - < scripts/demo-acceptance.py | tee "$report_dir/acceptance.json"
for route in / /transactions /alerts /metrics /audit /settings; do
  curl -fsS "http://127.0.0.1:13000$route" -o /dev/null
done
curl -fsS http://127.0.0.1:13000/api/config | tee "$report_dir/web-config.json"
# Bash 3.2 (the macOS system shell) has no mapfile/readarray.
ids=()
while IFS= read -r id; do
  [[ -n "$id" ]] && ids+=("$id")
done < <("${compose[@]}" ps -q)
(
  while true; do
    # Sample container resource use separately from request latency.
    docker stats --no-stream --format '{{json .}}' "${ids[@]}"
    sleep 5
  done
) > "$report_dir/resources.jsonl" &
monitor_pid=$!
"${compose[@]}" exec -T fraud-api python - < scripts/demo-sustained-check.py | tee "$report_dir/sustained.json"
kill "$monitor_pid" 2>/dev/null || true
wait "$monitor_pid" 2>/dev/null || true
monitor_pid=""
fingerprint() {
  "${compose[@]}" exec -T postgres psql -U fraud -d fraud -Atc \
    "SELECT count(*),md5(string_agg(row_to_json(t)::text, chr(10) ORDER BY transaction_id)) FROM transactions t;
     SELECT count(*),md5(string_agg(row_to_json(t)::text, chr(10) ORDER BY transaction_id)) FROM analyst_feedback t;
     SELECT count(*),md5(string_agg(row_to_json(t)::text, chr(10) ORDER BY id)) FROM audit_logs t;"
}
fingerprint > "$report_dir/before-restart.txt"
"${compose[@]}" restart fraud-api
"${compose[@]}" up -d --wait --wait-timeout 120
fingerprint > "$report_dir/after-restart.txt"
diff "$report_dir/before-restart.txt" "$report_dir/after-restart.txt"
curl -fsS http://127.0.0.1:18000/health/ready > "$report_dir/ready.json"
printf '\nFresh source build, web smoke, sustained load and restart persistence: PASS\nReports: %s\n' "$report_dir"
