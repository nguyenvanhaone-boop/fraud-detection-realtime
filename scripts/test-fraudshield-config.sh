#!/usr/bin/env bash
# Tests for fraudshield-config.sh against a throwaway infra directory (no Docker needed).
set -uo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
export FRAUDSHIELD_INFRA_DIR="$tmp"
cfg=(bash scripts/fraudshield-config.sh)
pass=0; fail=0
ok() { pass=$((pass + 1)); printf 'ok   %s\n' "$1"; }
bad() { fail=$((fail + 1)); printf 'FAIL %s\n' "$1"; }
expect_ok() { local name=$1; shift; if "$@" >"$tmp/out" 2>&1; then ok "$name"; else bad "$name"; cat "$tmp/out"; fi; }
expect_fail() { local name=$1; shift; if "$@" >"$tmp/out" 2>&1; then bad "$name (should fail)"; cat "$tmp/out"; else ok "$name"; fi; }

printf 'POSTGRES_PASSWORD=secret-not-shown\nAPI_PORT=8000\n' > "$tmp/.env.api"
printf 'DEMO_REVIEW_THRESHOLD=0.0011758743211919232\nDEMO_BLOCK_THRESHOLD=0.5\nPUBLIC_API_URL=http://127.0.0.1:8000\n' > "$tmp/.env.demo"
chmod 600 "$tmp"/.env.*

expect_ok "validate accepts the demo defaults" "${cfg[@]}" validate
expect_ok "show runs" "${cfg[@]}" show
grep -q secret-not-shown "$tmp/out" && bad "show hides POSTGRES_PASSWORD" || ok "show hides POSTGRES_PASSWORD"
[[ "$("${cfg[@]}" get WEB_PORT)" == 3000 ]] && ok "get falls back to compose default" || bad "get falls back to compose default"
[[ "$("${cfg[@]}" get FORWARDED_ALLOW_IPS)" == 127.0.0.1 ]] && ok "proxy trust defaults to uvicorn's 127.0.0.1" || bad "proxy trust defaults to uvicorn's 127.0.0.1"

expect_fail "rejects threshold above 1" "${cfg[@]}" set DEMO_REVIEW_THRESHOLD=1.5
expect_fail "rejects non-numeric threshold" "${cfg[@]}" set DEMO_BLOCK_THRESHOLD=abc
expect_fail "rejects block not above review" "${cfg[@]}" set DEMO_BLOCK_THRESHOLD=0.001
expect_fail "rejects privileged port" "${cfg[@]}" set API_PORT=80
expect_fail "rejects equal api and web ports" "${cfg[@]}" set WEB_PORT=8000
expect_fail "rejects bad bind address" "${cfg[@]}" set WEB_BIND_ADDRESS=999.1.1.1
expect_fail "rejects shell metacharacters" "${cfg[@]}" set 'PUBLIC_API_URL=http://x;rm'
expect_fail "rejects unknown key" "${cfg[@]}" set FOO=1
expect_fail "rejects trusting every proxy" "${cfg[@]}" set 'FORWARDED_ALLOW_IPS=*'
expect_fail "rejects bad proxy CIDR" "${cfg[@]}" set FORWARDED_ALLOW_IPS=172.18.0.1/40
expect_fail "refuses POSTGRES_PASSWORD" "${cfg[@]}" set POSTGRES_PASSWORD=x
[[ ! -d "$tmp/config-backups" ]] && ok "rejected changes write nothing" || bad "rejected changes write nothing"

before=$(cat "$tmp/.env.demo")
expect_ok "dry run succeeds" "${cfg[@]}" set --dry-run DEMO_REVIEW_THRESHOLD=0.01
[[ "$(cat "$tmp/.env.demo")" == "$before" ]] && ok "dry run leaves file unchanged" || bad "dry run leaves file unchanged"

expect_ok "set two keys" "${cfg[@]}" set DEMO_REVIEW_THRESHOLD=0.01 WEB_PORT=3100
[[ "$("${cfg[@]}" get DEMO_REVIEW_THRESHOLD)" == 0.01 ]] && ok "threshold updated in place" || bad "threshold updated in place"
[[ "$(grep -c '^DEMO_REVIEW_THRESHOLD=' "$tmp/.env.demo")" == 1 ]] && ok "no duplicate key lines" || bad "no duplicate key lines"
[[ "$("${cfg[@]}" get WEB_PORT)" == 3100 ]] && ok "missing key appended" || bad "missing key appended"
mode=$(stat -c %a "$tmp/.env.demo" 2>/dev/null || stat -f %Lp "$tmp/.env.demo")
[[ "$mode" == 600 ]] && ok "env file stays mode 600" || bad "env file stays mode 600 (got $mode)"
grep -q "DEMO_REVIEW_THRESHOLD: '0.0011758743211919232' -> '0.01'" "$tmp/config-backups/changes.log" && ok "change logged with old and new value" || bad "change logged with old and new value"
[[ "$(ls "$tmp/config-backups" | grep -c '^[0-9]')" == 1 ]] && ok "one backup created" || bad "one backup created"

expect_ok "set proxy gateway and subnet" "${cfg[@]}" set FORWARDED_ALLOW_IPS=172.18.0.1,172.19.0.0/16
grep -q '^FORWARDED_ALLOW_IPS=172.18.0.1,172.19.0.0/16$' "$tmp/.env.api" && ok "proxy trust written to .env.api" || bad "proxy trust written to .env.api"
expect_ok "set empty block disables block" "${cfg[@]}" set DEMO_BLOCK_THRESHOLD=
expect_ok "validate after changes" "${cfg[@]}" validate
expect_ok "rollback restores previous backup" "${cfg[@]}" rollback
[[ "$("${cfg[@]}" get DEMO_BLOCK_THRESHOLD)" == 0.5 ]] && ok "rollback brought back block threshold" || bad "rollback brought back block threshold"
expect_ok "history lists backups" "${cfg[@]}" history

mkdir "$tmp/.config.lock"
expect_fail "lock blocks concurrent change" "${cfg[@]}" set WEB_PORT=3200
rmdir "$tmp/.config.lock"

printf '\n%d passed, %d failed\n' "$pass" "$fail"
(( fail == 0 ))
