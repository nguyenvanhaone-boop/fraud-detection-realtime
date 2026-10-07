#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
env_file=infra/.env.api
if [[ "${1:-help}" == init ]]; then
  if [[ -e "$env_file" ]]; then
    echo 'infra/.env.api already exists; preserving credentials.'
    exit 0
  fi
  command -v openssl >/dev/null
  password="$(openssl rand -hex 32)"
  (umask 077; set -o noclobber; printf 'POSTGRES_PASSWORD=%s\nAPI_PORT=8000\n' "$password" > "$env_file")
  echo 'Created infra/.env.api (mode 600). Keep it with the database volume.'
  exit 0
fi
case "${1:-help}" in
  up|down|restart|logs|ps|smoke|config|create-user) ;;
  *) echo 'Usage: api-service.sh {init|up|down|restart|logs|ps|smoke|config|create-user USER ROLE}' >&2; exit 2 ;;
esac
[[ -f "$env_file" ]] || { echo 'Run: bash scripts/api-service.sh init' >&2; exit 1; }
compose=(docker compose --env-file "$env_file" -f infra/compose.api.yaml)
case "$1" in
  up) "${compose[@]}" up --build -d --wait --wait-timeout 180 ;;
  down) "${compose[@]}" down ;;
  restart) "${compose[@]}" restart fraud-api ;;
  logs) "${compose[@]}" logs --tail=100 ;;
  ps) "${compose[@]}" ps ;;
  config) "${compose[@]}" config --quiet ;;
  smoke) "${compose[@]}" exec -T fraud-api python - < scripts/api-smoke.py ;;
  create-user) "${compose[@]}" exec fraud-api python -m app.create_user "${2:?Username required}" "${3:?Role required}" ;;
esac
