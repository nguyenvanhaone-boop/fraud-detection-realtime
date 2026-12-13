#!/usr/bin/env bash
# Change FraudShield service parameters safely: validate, back up, log, optionally apply.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
infra="${FRAUDSHIELD_INFRA_DIR:-infra}"
api_env="$infra/.env.api"
demo_env="$infra/.env.demo"
backup_root="$infra/config-backups"
change_log="$backup_root/changes.log"
lock_dir="$infra/.config.lock"

usage() {
  cat <<'EOF'
Usage: fraudshield-config.sh COMMAND [ARGS]

  show                     Print effective parameters and where each comes from
  get KEY                  Print one parameter
  set [--dry-run] [--apply] KEY=VALUE [KEY=VALUE ...]
                           Validate, back up the env files, write the change and log it;
                           --apply recreates the affected containers and checks health
  validate                 Check the current files without changing anything
  history                  List backups and the change log
  rollback [--apply] [BACKUP_ID]
                           Restore the latest (or given) backup

Keys:
  DEMO_REVIEW_THRESHOLD    decimal 0-1, model score that opens a REVIEW alert   (.env.demo, api)
  DEMO_BLOCK_THRESHOLD     decimal 0-1 above review, or empty to disable block  (.env.demo, api)
  API_PORT                 1024-65535, host port of the API on 127.0.0.1        (.env.api, api)
  WEB_PORT                 1024-65535, host port of the dashboard               (.env.demo, web)
  WEB_BIND_ADDRESS         IPv4 address the dashboard binds to                  (.env.demo, web)
  PUBLIC_API_URL           http(s)://host:port the browser uses for the API     (.env.demo, web)
  WEB_ORIGINS              comma-separated http(s) origins allowed by the API   (.env.demo, api)
  FORWARDED_ALLOW_IPS      comma-separated IPv4/CIDR whose X-Forwarded-For the API trusts;
                           set to the Docker gateway by fraudshield-host.sh, never '*' (.env.api, api)

Thresholds are illustrative demo policy (DEC-021), not calibrated banking policy.
POSTGRES_PASSWORD is never shown or changed here.
EOF
}

die() { echo "error: $*" >&2; exit 1; }

# key -> "file service default"
key_info() {
  case "$1" in
    DEMO_REVIEW_THRESHOLD) echo "$demo_env api -" ;;
    DEMO_BLOCK_THRESHOLD) echo "$demo_env api -" ;;
    API_PORT) echo "$api_env api 8000" ;;
    WEB_PORT) echo "$demo_env web 3000" ;;
    WEB_BIND_ADDRESS) echo "$demo_env web 127.0.0.1" ;;
    PUBLIC_API_URL) echo "$demo_env web -" ;;
    FORWARDED_ALLOW_IPS) echo "$api_env api 127.0.0.1" ;;
    WEB_ORIGINS) echo "$demo_env api http://localhost:3000,http://127.0.0.1:3000,http://localhost:3100,http://127.0.0.1:3100,http://localhost:5173,http://127.0.0.1:5173" ;;
    *) return 1 ;;
  esac
}
KEYS="DEMO_REVIEW_THRESHOLD DEMO_BLOCK_THRESHOLD API_PORT WEB_PORT WEB_BIND_ADDRESS PUBLIC_API_URL WEB_ORIGINS FORWARDED_ALLOW_IPS"

file_value() { # file key -> value or nothing; exit 1 when absent
  [[ -f "$1" ]] || return 1
  awk -F= -v k="$2" '$1 == k { sub(/^[^=]*=/, ""); v = $0; found = 1 } END { if (found) print v; exit !found }' "$1"
}
effective() { # key -> value from file, else compose default ("" when none)
  local info file default
  info=$(key_info "$1"); file=${info%% *}; default=${info##* }
  file_value "$file" "$1" 2>/dev/null || { [[ "$default" == - ]] && echo "" || echo "$default"; }
}

is_prob() { [[ "$1" =~ ^(0(\.[0-9]+)?|1(\.0+)?|\.[0-9]+)$ ]]; }
is_port() { [[ "$1" =~ ^[0-9]{4,5}$ ]] && (( 10#$1 >= 1024 && 10#$1 <= 65535 )); }
is_ipv4() {
  [[ "$1" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || return 1
  local IFS=. o; for o in $1; do (( 10#$o <= 255 )) || return 1; done
}
is_origin() { [[ "$1" =~ ^https?://[A-Za-z0-9.-]+(:[0-9]{1,5})?$ ]]; }

check_value() { # key value -> message on stderr when invalid
  local k=$1 v=$2
  [[ "$v" != *[[:space:]\'\"\#\$\`\\]* ]] || { echo "$k: spaces, quotes, #, \$, backtick and backslash are not allowed" >&2; return 1; }
  case "$k" in
    DEMO_REVIEW_THRESHOLD) is_prob "$v" || { echo "$k must be a decimal in [0,1], got '$v'" >&2; return 1; } ;;
    DEMO_BLOCK_THRESHOLD) [[ -z "$v" ]] || is_prob "$v" || { echo "$k must be empty or a decimal in [0,1], got '$v'" >&2; return 1; } ;;
    API_PORT|WEB_PORT) is_port "$v" || { echo "$k must be a port 1024-65535, got '$v'" >&2; return 1; } ;;
    WEB_BIND_ADDRESS) is_ipv4 "$v" || { echo "$k must be an IPv4 address, got '$v'" >&2; return 1; } ;;
    PUBLIC_API_URL) [[ -z "$v" ]] || is_origin "$v" || { echo "$k must look like http://host:port, got '$v'" >&2; return 1; } ;;
    WEB_ORIGINS)
      local IFS=, o; [[ -n "$v" ]] || { echo "$k must not be empty" >&2; return 1; }
      for o in $v; do is_origin "$o" || { echo "$k: invalid origin '$o'" >&2; return 1; }; done ;;
    FORWARDED_ALLOW_IPS)
      local IFS=, a; [[ -n "$v" ]] || { echo "$k must not be empty" >&2; return 1; }
      for a in $v; do
        is_ipv4 "${a%/*}" && { [[ "$a" != */* ]] || { [[ "${a#*/}" =~ ^[0-9]{1,2}$ ]] && (( 10#${a#*/} <= 32 )); }; } \
          || { echo "$k: '$a' is not an IPv4 address or CIDR ('*' is not allowed)" >&2; return 1; }
      done ;;
  esac
}

# Cross-checks on a full set of effective values passed as KEY=VALUE lines on stdin.
check_combination() {
  local review block api_port web_port public origins problems=0 warnings=0
  while IFS='=' read -r k v; do
    case "$k" in
      DEMO_REVIEW_THRESHOLD) review=$v ;; DEMO_BLOCK_THRESHOLD) block=$v ;;
      API_PORT) api_port=$v ;; WEB_PORT) web_port=$v ;;
      PUBLIC_API_URL) public=$v ;; WEB_ORIGINS) origins=$v ;;
    esac
  done
  if [[ -z "${review:-}" ]]; then
    echo "DEMO_REVIEW_THRESHOLD is required by the demo policy (compose.demo.yaml)" >&2; problems=1
  elif [[ -n "${block:-}" ]] && ! awk -v r="$review" -v b="$block" 'BEGIN { exit !(b > r) }'; then
    echo "DEMO_BLOCK_THRESHOLD ($block) must be greater than DEMO_REVIEW_THRESHOLD ($review)" >&2; problems=1
  fi
  if [[ -n "${api_port:-}" && "$api_port" == "${web_port:-}" ]]; then
    echo "API_PORT and WEB_PORT must differ" >&2; problems=1
  fi
  if [[ -n "${public:-}" && "$public" =~ :([0-9]+)$ && "${BASH_REMATCH[1]}" != "${api_port:-}" ]]; then
    echo "warning: PUBLIC_API_URL uses port ${BASH_REMATCH[1]} but API_PORT is ${api_port:-}; fine only behind a tunnel or proxy" >&2; warnings=1
  fi
  if [[ ",${origins:-}," != *":${web_port:-3000},"* ]]; then
    echo "warning: no WEB_ORIGINS entry uses WEB_PORT ${web_port:-3000}; browser writes will get HTTP 403" >&2; warnings=1
  fi
  return $problems
}

effective_lines() { local k; for k in $KEYS; do echo "$k=$(effective "$k")"; done; }

write_key() { # file key value: replace or append, atomic, mode 600
  local file=$1 k=$2 v=$3 tmp
  tmp=$(umask 077; mktemp "$file.XXXXXX")
  if [[ -f "$file" ]]; then
    awk -F= -v k="$k" -v v="$v" 'BEGIN { done = 0 } $1 == k { print k "=" v; done = 1; next } { print } END { if (!done) print k "=" v }' "$file" > "$tmp"
  else
    printf '%s=%s\n' "$k" "$v" > "$tmp"
  fi
  chmod 600 "$tmp"; mv "$tmp" "$file"
}

acquire_lock() {
  mkdir "$lock_dir" 2>/dev/null || die "another configuration change is running (remove $lock_dir if stale)"
  trap 'rmdir "$lock_dir" 2>/dev/null || true' EXIT
}

backup_files() { # -> backup id
  local id; id=$(date -u +%Y%m%dT%H%M%SZ)-$$
  mkdir -p "$backup_root/$id"; chmod 700 "$backup_root" "$backup_root/$id"
  local f; for f in "$api_env" "$demo_env"; do [[ -f "$f" ]] && cp -p "$f" "$backup_root/$id/"; done
  echo "$id"
}

log_change() { printf '%s user=%s %s\n' "$(date -u +%FT%TZ)" "$(id -un)" "$*" >> "$change_log"; chmod 600 "$change_log"; }

apply_services() { # list of services: api web
  [[ -f "$api_env" && -f "$demo_env" ]] || die "run: bash scripts/demo-service.sh init"
  local api=(docker compose --env-file "$api_env" --env-file "$demo_env" -f infra/compose.api.yaml -f infra/compose.lightgbm.yaml -f infra/compose.demo.yaml)
  local web=(docker compose -p infra --env-file "$demo_env" -f infra/compose.web.yaml)
  if [[ " $* " == *" api "* ]]; then
    echo "Recreating fraud-api with the new configuration..."
    "${api[@]}" up -d --wait --wait-timeout 180 fraud-api
    curl -fsS "http://127.0.0.1:$(effective API_PORT)/health/ready"; echo
  fi
  if [[ " $* " == *" web "* ]]; then
    echo "Recreating fraud-web with the new configuration..."
    "${web[@]}" up -d --wait --wait-timeout 180
    local host; host=$(effective WEB_BIND_ADDRESS); [[ "$host" == 0.0.0.0 ]] && host=127.0.0.1
    curl -fsS "http://$host:$(effective WEB_PORT)/api/config"; echo
  fi
}

cmd_show() {
  local k info file v source
  printf '%-22s %-48s %s\n' KEY VALUE SOURCE
  for k in $KEYS; do
    info=$(key_info "$k"); file=${info%% *}
    if v=$(file_value "$file" "$k" 2>/dev/null); then source=$file; else v=$(effective "$k"); source="default"; fi
    printf '%-22s %-48s %s\n' "$k" "${v:-<empty>}" "$source"
  done
  if file_value "$api_env" POSTGRES_PASSWORD >/dev/null 2>&1; then
    printf '%-22s %-48s %s\n' POSTGRES_PASSWORD "<set, hidden>" "$api_env"
  fi
}

cmd_set() {
  local dry=0 apply=0 pairs=() p k v
  while (( $# )); do
    case "$1" in --dry-run) dry=1 ;; --apply) apply=1 ;; *=*) pairs+=("$1") ;; *) die "expected KEY=VALUE, got '$1'" ;; esac
    shift
  done
  (( ${#pairs[@]} )) || die "nothing to set; see --help"
  local bad=0 services="" proposed
  proposed=$(effective_lines)
  for p in "${pairs[@]}"; do
    k=${p%%=*}; v=${p#*=}
    [[ "$k" == POSTGRES_PASSWORD ]] && die "POSTGRES_PASSWORD must match the existing database volume; it is not changed here"
    key_info "$k" >/dev/null || die "unknown key '$k'"
    check_value "$k" "$v" || bad=1
    proposed=$(printf '%s\n' "$proposed" | awk -F= -v k="$k" -v v="$v" '$1 == k { print k "=" v; next } { print }')
  done
  (( bad == 0 )) || die "no changes written"
  printf '%s\n' "$proposed" | check_combination || die "no changes written"
  for p in "${pairs[@]}"; do
    k=${p%%=*}; v=${p#*=}
    printf '%-22s %s -> %s\n' "$k" "$(effective "$k")" "${v:-<empty>}"
    services="$services $(key_info "$k" | awk '{ print $2 }')"
  done
  if (( dry )); then echo "dry run: nothing written"; return 0; fi
  acquire_lock
  local id; id=$(backup_files)
  for p in "${pairs[@]}"; do
    k=${p%%=*}; v=${p#*=}
    log_change "backup=$id $k: '$(effective "$k")' -> '$v'"
    write_key "$(key_info "$k" | awk '{ print $1 }')" "$k" "$v"
  done
  echo "Saved. Backup: $backup_root/$id"
  services=$(printf '%s\n' $services | sort -u | tr '\n' ' ')
  if (( apply )); then apply_services $services; else echo "Not applied. Run again with --apply, or restart:$services"; fi
}

cmd_rollback() {
  local apply=0 id=""
  while (( $# )); do case "$1" in --apply) apply=1 ;; *) id=$1 ;; esac; shift; done
  [[ -d "$backup_root" ]] || die "no backups yet"
  [[ -n "$id" ]] || id=$(ls -1 "$backup_root" | grep -E '^[0-9]{8}T' | sort | tail -1)
  [[ -n "$id" && -d "$backup_root/$id" ]] || die "backup '$id' not found"
  acquire_lock
  local f; for f in "$backup_root/$id"/.env.*; do [[ -e "$f" ]] && cp -p "$f" "$infra/"; done
  log_change "rollback restored backup=$id"
  echo "Restored $backup_root/$id"
  if (( apply )); then apply_services api web; else echo "Not applied. Run with --apply to recreate api and web."; fi
}

case "${1:-help}" in
  show) cmd_show ;;
  get) shift; key_info "${1:-}" >/dev/null || die "unknown key '${1:-}'"; effective "$1" ;;
  set) shift; cmd_set "$@" ;;
  validate)
    rc=0; for k in $KEYS; do v=$(effective "$k"); if [[ -n "$v" ]]; then check_value "$k" "$v" || rc=1; fi; done
    effective_lines | check_combination || rc=1
    (( rc == 0 )) && echo "Configuration OK"; exit $rc ;;
  history)
    [[ -d "$backup_root" ]] || { echo "no backups yet"; exit 0; }
    ls -1 "$backup_root" | grep -E '^[0-9]{8}T' || true
    [[ -f "$change_log" ]] && { echo "--- $change_log"; tail -n 20 "$change_log"; } ;;
  rollback) shift; cmd_rollback "$@" ;;
  -h|--help|help) usage ;;
  *) usage >&2; exit 2 ;;
esac
