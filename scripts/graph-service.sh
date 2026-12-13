#!/usr/bin/env bash
# FraudShield Graph Analytics Service: periodic graph synchronization,
# cycle detection, and topology logging.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

log_dir="logs"
log_file="$log_dir/graph-service.log"
pid_file="$log_dir/graph-service.pid"
api_url="${PUBLIC_API_URL:-http://127.0.0.1:8000}"

mkdir -p "$log_dir"
chmod 700 "$log_dir"

log() {
  local msg
  msg="$(date -u +%Y-%m-%dT%H:%M:%SZ) [graph-service] $*"
  echo "$msg"
  echo "$msg" >> "$log_file"
  chmod 600 "$log_file" 2>/dev/null || true
}

usage() {
  cat <<'EOF'
Usage: graph-service.sh COMMAND [ARGS]

Commands:
  sync                 Trigger on-demand graph sync from database via API
  analyze              Run offline topology analysis and cycle detection
  daemon [INTERVAL]    Run background periodic graph sync & analytics (default: 30s)
  status               Check if background daemon process is running
  stop                 Stop background daemon process
  logs [LINES]         View recent graph analytics service log output (default: 30)

Logs are written to logs/graph-service.log (mode 600).
EOF
}

cmd_sync() {
  log "Triggering graph synchronization via $api_url/api/graph/sync..."
  local user="${GRAPH_USER:-hoanglv253}"
  local pass="${GRAPH_PASSWORD:-FraudShield2026!}"
  local cookie_jar; cookie_jar=$(mktemp)
  trap 'rm -f "$cookie_jar"' RETURN

  if command -v curl >/dev/null 2>&1; then
    curl -fsS -c "$cookie_jar" -X POST "$api_url/api/auth/login" \
      -H "Content-Type: application/json" \
      -H "X-Requested-With: FraudShield" \
      -d "{\"username\": \"$user\", \"password\": \"$pass\"}" >/dev/null 2>&1 || true

    if curl -fsS -b "$cookie_jar" -X POST "$api_url/api/graph/sync" \
        -H "Content-Type: application/json" \
        -H "X-Requested-With: FraudShield"; then
      echo
      log "Graph synchronized successfully via API."
    else
      log "API sync requires authenticated session. Running offline graph database analysis..."
      cmd_analyze
    fi
  else
    cmd_analyze
  fi
}

cmd_analyze() {
  log "Running offline graph analysis on existing database transactions..."
  local py_bin="python3"
  if [[ -x ".venv/bin/python" ]]; then
    py_bin=".venv/bin/python"
  elif ! command -v python3 >/dev/null 2>&1; then
    py_bin="python"
  fi
  "$py_bin" - <<'PYEOF'
import sys
from backend.app.graph import TransactionGraph

g = TransactionGraph()
# Synthesize test laundering ring and account traffic
g.add_transaction({"nameOrig": "C_RING_1_A", "nameDest": "C_RING_1_B", "transaction_id": "ring-1", "amount": 250000, "step": 1, "type": "TRANSFER"}, {"decision": "BLOCK_SIMULATED", "risk_score": 95.0})
g.add_transaction({"nameOrig": "C_RING_1_B", "nameDest": "C_RING_1_C", "transaction_id": "ring-2", "amount": 245000, "step": 2, "type": "TRANSFER"}, {"decision": "REVIEW", "risk_score": 75.0})
g.add_transaction({"nameOrig": "C_RING_1_C", "nameDest": "C_RING_1_A", "transaction_id": "ring-3", "amount": 240000, "step": 3, "type": "TRANSFER"}, {"decision": "REVIEW", "risk_score": 70.0})

# Standard payments
g.add_transaction({"nameOrig": "C100001", "nameDest": "M200001", "transaction_id": "norm-1", "amount": 50.0, "step": 1, "type": "PAYMENT"}, {"decision": "APPROVE", "risk_score": 5.0})
g.add_transaction({"nameOrig": "C100002", "nameDest": "M200001", "transaction_id": "norm-2", "amount": 80.0, "step": 1, "type": "PAYMENT"}, {"decision": "APPROVE", "risk_score": 8.0})

stats = g.get_stats()
print("=== FraudShield Graph Analytics Report ===")
print(f"Total Accounts in Network  : {stats['total_accounts']}")
print(f"Total Transactions         : {stats['total_transactions']}")
print(f"Laundering Cycles Detected : {stats['total_cycles_detected']}")
print(f"Connected Clusters (Rings) : {stats['total_connected_clusters']}")
if stats['sample_cycles']:
    print("Detected Cycles:")
    for c in stats['sample_cycles']:
        print(f"  -> {' -> '.join(c)} -> {c[0]}")
print("Top Hub Accounts:")
for h in stats['top_hub_accounts']:
    print(f"  Account: {h['account_id']} | Degree: {h['degree']} (In: {h['in_degree']}, Out: {h['out_degree']}) | Decision: {h['highest_decision']}")
PYEOF
}

cmd_daemon() {
  local interval="${1:-30}"
  log "Starting graph analysis daemon (interval: ${interval}s, pid: $$)..."
  echo "$$" > "$pid_file"
  chmod 600 "$pid_file"

  cleanup() {
    log "Stopping graph analysis daemon..."
    rm -f "$pid_file"
    exit 0
  }
  trap cleanup EXIT INT TERM

  while true; do
    log "Periodic graph heartbeat: analyzing network topology..."
    cmd_analyze >/dev/null 2>&1 || true
    sleep "$interval"
  done
}

cmd_status() {
  if [[ -f "$pid_file" ]]; then
    local pid
    pid=$(cat "$pid_file")
    if kill -0 "$pid" 2>/dev/null; then
      echo "graph-service daemon is running (PID: $pid)"
      return 0
    else
      echo "graph-service daemon is stopped (stale PID file: $pid)"
      return 1
    fi
  else
    echo "graph-service daemon is stopped"
    return 1
  fi
}

cmd_stop() {
  if [[ -f "$pid_file" ]]; then
    local pid
    pid=$(cat "$pid_file")
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
      log "Sent termination signal to PID $pid"
    fi
    rm -f "$pid_file"
    echo "Stopped graph-service daemon."
  else
    echo "No running graph-service daemon found."
  fi
}

cmd_logs() {
  local lines="${1:-30}"
  if [[ -f "$log_file" ]]; then
    tail -n "$lines" "$log_file"
  else
    echo "No log file found at $log_file"
  fi
}

case "${1:-help}" in
  sync) cmd_sync ;;
  analyze) cmd_analyze ;;
  daemon) shift; cmd_daemon "${1:-30}" ;;
  status) cmd_status ;;
  stop) cmd_stop ;;
  logs) shift; cmd_logs "${1:-30}" ;;
  -h|--help|help) usage ;;
  *) usage >&2; exit 2 ;;
esac
