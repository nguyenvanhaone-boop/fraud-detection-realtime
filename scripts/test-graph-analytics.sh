#!/usr/bin/env bash
# Automated test suite for Graph Analytics (Algorithms, Features, Service CLI).
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

pass=0
fail=0

ok() { pass=$((pass + 1)); printf 'ok   %s\n' "$1"; }
bad() { fail=$((fail + 1)); printf 'FAIL %s\n' "$1"; }

expect_ok() {
  local name="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    ok "$name"
  else
    bad "$name"
  fi
}

expect_fail() {
  local name="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    bad "$name (expected failure)"
  else
    ok "$name"
  fi
}

echo "=== Running FraudShield Graph Analytics Test Suite ==="

py_bin="python3"
if [[ -x ".venv/bin/python" ]]; then
  py_bin=".venv/bin/python"
elif ! command -v python3 >/dev/null 2>&1; then
  py_bin="python"
fi

# 1. Run Python Graph Algorithm & Feature Unit Tests
expect_ok "Python graph unit tests (BFS, DFS, Cycles, Components, Features)" "$py_bin" -m unittest backend.tests.test_graph

# 2. Test graph-service.sh CLI commands
expect_ok "graph-service.sh help works" bash scripts/graph-service.sh help
expect_ok "graph-service.sh analyze executes" bash scripts/graph-service.sh analyze
expect_fail "graph-service.sh status returns non-zero when stopped" bash scripts/graph-service.sh status

# 3. Verify logs directory and log permissions
if [[ -f logs/graph-service.log ]]; then
  ok "graph-service.log exists"
else
  bad "graph-service.log missing"
fi

printf '\n%d passed, %d failed\n' "$pass" "$fail"
(( fail == 0 ))
