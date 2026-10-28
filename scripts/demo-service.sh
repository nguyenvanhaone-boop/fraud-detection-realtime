#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
action=${1:-help}
case "$action" in
  init)
    bash scripts/api-service.sh init
    if [[ ! -e infra/.env.demo ]]; then
      (umask 077; set -o noclobber; cat > infra/.env.demo <<'EOF'
# Review uses the LightGBM validation threshold for demonstration only.
# Block 0.5 is illustrative, not calibrated or a claimed optimal threshold.
DEMO_REVIEW_THRESHOLD=0.0011758743211919232
DEMO_BLOCK_THRESHOLD=0.5
PUBLIC_API_URL=http://127.0.0.1:8100
EOF
      )
    fi
    exit 0 ;;
  up|ps|logs|acceptance|load-check|capacity-check|rollback) ;;
  *) echo 'Usage: demo-service.sh {init|up|ps|logs|acceptance|load-check|capacity-check|rollback}' >&2; exit 2 ;;
esac
[[ -f infra/.env.api && -f infra/.env.demo ]] || { echo 'Run demo-service.sh init first' >&2; exit 1; }
api=(docker compose --env-file infra/.env.api --env-file infra/.env.demo -f infra/compose.api.yaml -f infra/compose.lightgbm.yaml -f infra/compose.demo.yaml)
web=(docker compose -p infra --env-file infra/.env.demo -f infra/compose.web.yaml)
case "$action" in
  up)
    [[ -f ml/artifacts/lightgbm_v1.json && -f ml/artifacts/lightgbm_v1.txt ]]
    "${api[@]}" config --quiet
    "${api[@]}" build
    "${web[@]}" build
    "${api[@]}" up -d --wait --wait-timeout 180
    "${web[@]}" up -d --wait --wait-timeout 180 ;;
  ps) "${api[@]}" ps; "${web[@]}" ps ;;
  logs) "${api[@]}" logs --tail=60; "${web[@]}" logs --tail=30 ;;
  acceptance) "${api[@]}" exec -T fraud-api python - < scripts/demo-acceptance.py ;;
  load-check) "${api[@]}" exec -T fraud-api python - < scripts/demo-load-check.py ;;
  capacity-check) "${api[@]}" exec -T fraud-api python - < scripts/demo-capacity-check.py ;;
  rollback)
    SCORING_MODEL=baseline API_BUILD_TARGET=runtime docker compose --env-file infra/.env.api -f infra/compose.api.yaml up --build -d --wait --wait-timeout 180 ;;
esac
