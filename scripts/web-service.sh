#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
compose=(docker compose -f infra/compose.web.yaml)
case "${1:-help}" in
  up) "${compose[@]}" up --build -d --wait ;;
  down) "${compose[@]}" down ;;
  restart) "${compose[@]}" restart fraud-web ;;
  logs) "${compose[@]}" logs --tail=100 fraud-web ;;
  ps) "${compose[@]}" ps ;;
  smoke)
    "${compose[@]}" exec -T fraud-web node -e '
      (async () => {
        for (const route of ["/", "/metrics", "/transactions"]) {
          const r = await fetch("http://127.0.0.1:3000" + route, {signal: AbortSignal.timeout(5000)});
          const html = await r.text();
          if (!r.ok || !html.includes("FraudShield")) throw new Error(route + ": invalid response");
          console.log(route + ": OK");
        }
      })().catch(e => { console.error(e); process.exit(1); });'
    ;;
  *) printf 'Usage: %s {up|down|restart|logs|ps|smoke}\n' "$0" >&2; exit 2 ;;
esac
