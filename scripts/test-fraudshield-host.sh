#!/usr/bin/env bash
# Tests for fraudshield-host.sh: rendering, option checks and --dry-run (writes nothing).
# As root on a throwaway Ubuntu container it also runs nginx -t and systemd-analyze verify
# on the rendered files; it never installs anything on the host.
set -uo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)" || exit 1
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
host=(bash scripts/fraudshield-host.sh)
export FRAUDSHIELD_BACKUP_DIR="$tmp/backups"
pass=0; fail=0
ok() { pass=$((pass + 1)); printf 'ok   %s\n' "$1"; }
bad() { fail=$((fail + 1)); printf 'FAIL %s\n' "$1"; }
expect_ok() { local name=$1; shift; if "$@" >"$tmp/out" 2>&1; then ok "$name"; else bad "$name"; cat "$tmp/out"; fi; }
expect_fail() { local name=$1; shift; if "$@" >"$tmp/out" 2>&1; then bad "$name (should fail)"; cat "$tmp/out"; else ok "$name"; fi; }
has() { grep -qE -- "$2" "$1" && ok "$3" || bad "$3"; }

# Fake source checkout: only what the installer reads (artifacts + optional env files).
src="$tmp/src"; mkdir -p "$src/ml/artifacts" "$src/infra"
touch "$src/ml/artifacts/lightgbm_v1.json" "$src/ml/artifacts/lightgbm_v1.txt"
common=(--source "$src" --app-dir "$tmp/app" --server-name 192.0.2.10)

expect_ok "render templates" "${host[@]}" render "$tmp/r" --server-name demo.example --source "$src"
unit="$tmp/r/fraudshield.service"; site="$tmp/r/fraudshield.conf"
grep -q '@[A-Z_]*@' "$unit" "$site" && bad "no placeholders left" || ok "no placeholders left"
has "$unit" '^User=fraudshield$' "unit runs as fraudshield"
has "$unit" '^WorkingDirectory=/opt/fraudshield$' "unit uses /opt/fraudshield"
has "$unit" '^WantedBy=multi-user.target$' "unit starts at boot"
has "$unit" 'up -d --no-build --wait' "unit starts compose without building"
has "$site" 'server_name demo.example;' "nginx server_name rendered"
has "$site" 'server 127.0.0.1:3000;' "nginx web upstream on loopback default port"
has "$site" 'server 127.0.0.1:8000;' "nginx api upstream on loopback default port"
has "$site" 'proxy_set_header Upgrade \$http_upgrade;' "nginx forwards WebSocket Upgrade"
has "$site" 'location = /ws/events' "nginx routes /ws/events"
has "$site" 'location = /api/config' "nginx keeps /api/config on the web"
has "$site" 'location \^~ /metrics' "nginx blocks API /metrics"
has "$site" 'proxy_set_header X-Forwarded-For \$remote_addr;' "nginx overwrites X-Forwarded-For"
grep -q 'proxy_add_x_forwarded_for' "$site" && bad "client X-Forwarded-For never appended" || ok "client X-Forwarded-For never appended"
has "$site" 'limit_req zone=fraudshield_login burst=5 nodelay;' "nginx rate-limits login"
api_locs=$(awk '/^ *location/ { loc = $0 } /proxy_pass http:\/\/fraudshield_api;/ { print loc }' "$site")
if [[ -n "$api_locs" ]] && ! grep -Ev 'location (/api/|/health/|= /ws/events|= /api/auth/login) \{' <<<"$api_locs" | grep -q .; then
  ok "API upstream only behind allowlisted paths"
else bad "API upstream only behind allowlisted paths"; echo "$api_locs"; fi

printf 'API_PORT=8100\n' > "$src/infra/.env.api"; printf 'WEB_PORT=3100\nDEMO_REVIEW_THRESHOLD=0.5\n' > "$src/infra/.env.demo"
expect_ok "render with custom ports" "${host[@]}" render "$tmp/r2" --source "$src" --server-name x.example
has "$tmp/r2/fraudshield.conf" 'server 127.0.0.1:3100;' "web port read from env file"
has "$tmp/r2/fraudshield.conf" 'server 127.0.0.1:8100;' "api port read from env file"
rm -f "$src"/infra/.env.*

expect_fail "rejects server name with spaces" "${host[@]}" render "$tmp/r3" --server-name 'a b'
expect_fail "rejects relative app dir" "${host[@]}" install --dry-run --app-dir opt/x
expect_fail "rejects bad CIDR" "${host[@]}" install --dry-run --allow-from 10.0.0/abc
expect_fail "rejects bad ssh port" "${host[@]}" install --dry-run --ssh-port 70000
expect_fail "rejects unknown option" "${host[@]}" install --dry-run --bogus
if [[ "$(uname -s)" != Linux || "$(id -u)" -ne 0 ]]; then
  expect_fail "real install refuses without root/Linux" "${host[@]}" install "${common[@]}"
fi

expect_ok "install --dry-run" "${host[@]}" install --dry-run "${common[@]}"
has "$tmp/out" 'dry run: nothing was changed' "dry run reports no change"
has "$tmp/out" 'ufw limit 22/tcp' "dry run keeps SSH open (rate limited)"
has "$tmp/out" 'ufw allow 80/tcp' "dry run opens HTTP 80"
grep -Eq 'ufw allow (3000|8000)' "$tmp/out" && bad "app ports not opened" || ok "app ports not opened"
has "$tmp/out" 'PUBLIC_API_URL=http://192.0.2.10' "dry run points browser at nginx origin"
[[ ! -e "$tmp/app" && ! -e "$tmp/backups" ]] && ok "dry run wrote nothing" || bad "dry run wrote nothing"

expect_ok "dry run with --allow-from and --ssh-port" "${host[@]}" install --dry-run "${common[@]}" --allow-from 10.0.0.0/24 --ssh-port 2222
has "$tmp/out" 'ufw limit from 10.0.0.0/24 to any port 2222 proto tcp' "SSH restricted to CIDR"
expect_ok "dry run with --no-ufw" "${host[@]}" install --dry-run "${common[@]}" --no-ufw
grep -q '\[dry-run\] ufw' "$tmp/out" && bad "--no-ufw skips firewall" || ok "--no-ufw skips firewall"

printf 'WEB_BIND_ADDRESS=0.0.0.0\n' > "$src/infra/.env.demo"
expect_fail "refuses non-loopback web bind" "${host[@]}" install --dry-run "${common[@]}"
rm -f "$src/infra/.env.demo" "$src/ml/artifacts/lightgbm_v1.txt"
expect_fail "refuses missing LightGBM artifacts" "${host[@]}" install --dry-run "${common[@]}"

expect_ok "history without backups" "${host[@]}" history
expect_fail "uninstall without pre-install backup" "${host[@]}" uninstall --dry-run
expect_fail "rollback without backups" "${host[@]}" rollback --dry-run

# System validators: only as root on a throwaway Linux box (CI container, VM).
if [[ "$(id -u)" -eq 0 ]] && command -v nginx >/dev/null; then
  printf 'pid %s/nginx.pid;\nerror_log %s/error.log;\nevents {}\nhttp {\n include %s;\n}\n' "$tmp" "$tmp" "$site" > "$tmp/nginx.conf"
  expect_ok "nginx -t on rendered site" nginx -t -c "$tmp/nginx.conf"
fi
if [[ "$(id -u)" -eq 0 ]] && command -v systemd-analyze >/dev/null; then
  if [[ ! -x /usr/bin/docker ]]; then
    echo "skip: docker not installed (systemd-analyze verify needs /usr/bin/docker)"
  elif systemd-analyze verify "$unit" >"$tmp/out" 2>&1 && ! grep -qi 'fraudshield.service:' "$tmp/out"; then
    ok "systemd-analyze verify on rendered unit"
  else bad "systemd-analyze verify on rendered unit"; cat "$tmp/out"; fi
fi

# verify's WebSocket probe: a key that is not 16 bytes makes the API answer 400, not 101.
ws_key=$(grep -o 'Sec-WebSocket-Key: [A-Za-z0-9+/=]*' scripts/fraudshield-host.sh | head -1 | cut -d' ' -f2)
if [[ "$(printf '%s' "$ws_key" | base64 -d 2>/dev/null | wc -c | tr -d ' ')" == 16 ]]; then
  ok "verify WebSocket key decodes to 16 bytes (RFC 6455)"
else bad "verify WebSocket key decodes to 16 bytes (RFC 6455)"; fi

printf '\n%d passed, %d failed\n' "$pass" "$fail"
(( fail == 0 ))
