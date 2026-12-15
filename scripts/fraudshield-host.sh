#!/usr/bin/env bash
# OPS-05: run the FraudShield demo stack as a systemd service behind Nginx with ufw.
# Idempotent install, read-only verify, backup of every system file it changes,
# rollback and uninstall. See docs/HOST_SERVICE.md and DEC-025.
set -euo pipefail
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

service_user=fraudshield
service_home=/var/lib/fraudshield
app_dir=/opt/fraudshield
unit_name=fraudshield.service
backup_root=${FRAUDSHIELD_BACKUP_DIR:-/var/backups/fraudshield}
unit_path=/etc/systemd/system/$unit_name
site_avail=/etc/nginx/sites-available/fraudshield
site_enabled=/etc/nginx/sites-enabled/fraudshield
default_site=/etc/nginx/sites-enabled/default
ufw_files=(/etc/ufw/user.rules /etc/ufw/user6.rules /etc/ufw/ufw.conf /etc/default/ufw)

dry=0 use_ufw=1 server_name="" ssh_port="" allow_from="" source_dir=$repo

usage() {
  cat <<'EOF'
Usage: sudo bash scripts/fraudshield-host.sh COMMAND [OPTIONS]

  install    Create the service user, copy the checkout to the app dir, build images,
             install the systemd unit and Nginx site, configure ufw. Safe to re-run.
  verify     Read-only acceptance checks (systemd, Nginx, WebSocket, ufw, permissions)
  rollback [ID]
             Restore system files from a backup (default: latest timestamped one)
  uninstall  Stop/disable the unit and restore the pre-install state of the unit,
             Nginx site and ufw. Keeps the user, app dir and database volume.
  history    List backups
  render DIR Write the rendered unit and Nginx site into DIR (no root, for review/tests)

Options:
  --dry-run            Print what would change; write nothing (works without root)
  --server-name NAME   Host name or IPv4 the browser uses (default: first IP of hostname -I)
  --app-dir DIR        Deployment directory (default /opt/fraudshield)
  --source DIR         Checkout to deploy from (default: this repository)
  --ssh-port N         SSH port to keep open (default: detected from sshd, else 22)
  --allow-from CIDR    Only allow SSH/HTTP from this network (default: anywhere)
  --no-ufw             Do not touch the firewall

Ports: public 22/tcp (SSH, rate limited) and 80/tcp (Nginx). Web 3000, API 8000 and
MLflow 5050, Prometheus 9090, Grafana 3300 stay on 127.0.0.1 (SSH tunnel). Nginx proxies only
/api/, /health/ and /ws/events to the API; /metrics returns 404. No real banking data; network/IP signals in the demo are simulated.
EOF
}

die() { echo "error: $*" >&2; exit 1; }
note() { printf '==> %s\n' "$*"; }
run() { if (( dry )); then printf '[dry-run] %s\n' "$*"; else "$@"; fi; }
have() { command -v "$1" >/dev/null 2>&1; }
as_service() { runuser -u "$service_user" -- env HOME="$service_home" "$@"; }

parse_options() {
  while (( $# )); do
    case "$1" in
      --dry-run) dry=1 ;;
      --no-ufw) use_ufw=0 ;;
      --server-name) server_name=${2:?--server-name needs a value}; shift ;;
      --app-dir) app_dir=${2:?--app-dir needs a value}; shift ;;
      --source) source_dir=${2:?--source needs a value}; shift ;;
      --ssh-port) ssh_port=${2:?--ssh-port needs a value}; shift ;;
      --allow-from) allow_from=${2:?--allow-from needs a value}; shift ;;
      *) die "unknown option '$1' (see --help)" ;;
    esac
    shift
  done
  [[ "$app_dir" =~ ^/[A-Za-z0-9._/-]+$ && "$app_dir" != / ]] || die "--app-dir must be an absolute path without spaces"
  app_dir=${app_dir%/}
  if [[ -n "$ssh_port" ]]; then
    [[ "$ssh_port" =~ ^[0-9]{1,5}$ ]] && (( 10#$ssh_port >= 1 && 10#$ssh_port <= 65535 )) || die "--ssh-port must be 1-65535"
  fi
  [[ -z "$allow_from" || "$allow_from" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}(/[0-9]{1,2})?$ ]] || die "--allow-from must be IPv4 or IPv4/CIDR"
  if [[ -n "$server_name" ]]; then
    [[ "$server_name" =~ ^[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$ ]] || die "--server-name must be a host name or IPv4 address"
  fi
}

default_server_name() {
  [[ -n "$server_name" ]] && return
  server_name=$(hostname -I 2>/dev/null | awk '{ print $1 }' || true)
  [[ -n "$server_name" ]] || server_name=$(hostname 2>/dev/null || echo localhost)
}

require_root() {
  (( dry )) && return 0
  [[ "$(uname -s)" == Linux ]] || die "run this on the Ubuntu VM, not on $(uname -s)"
  [[ "${EUID:-$(id -u)}" -eq 0 ]] || die "run with sudo (or add --dry-run to preview)"
}

# Effective config value from the deployed env files if present, else from the source checkout.
cfg_get() {
  local infra=$source_dir/infra
  [[ -d "$app_dir/infra" ]] && infra=$app_dir/infra
  FRAUDSHIELD_INFRA_DIR=$infra bash "$repo/scripts/fraudshield-config.sh" get "$1"
}

render_unit() {
  sed -e "s|@APP_DIR@|$app_dir|g" -e "s|@SERVICE_USER@|$service_user|g" -e "s|@SERVICE_HOME@|$service_home|g" \
    "$repo/infra/systemd/fraudshield.service"
}
render_nginx() {
  sed -e "s|@SERVER_NAME@|$server_name|g" -e "s|@WEB_PORT@|$(cfg_get WEB_PORT)|g" -e "s|@API_PORT@|$(cfg_get API_PORT)|g" \
    "$repo/infra/nginx/fraudshield.conf"
}

# install_file SRC DEST: replace DEST (root:root 644) only when content differs.
install_file() {
  local src=$1 dest=$2
  if [[ -f "$dest" ]] && cmp -s "$src" "$dest"; then echo "unchanged $dest"; return 0; fi
  if (( dry )); then
    echo "[dry-run] write $dest:"
    if [[ -f "$dest" ]]; then { diff -u "$dest" "$src" || true; } | sed 's/^/    /'; else sed 's/^/    + /' "$src"; fi
    return 0
  fi
  install -D -m 0644 -o root -g root "$src" "$dest"; echo "wrote $dest"
}

# ---------- backups ----------------------------------------------------------

managed_paths() { printf '%s\n' "$unit_path" "$site_avail" "$site_enabled" "$default_site"; }

ufw_state() {
  if ! have ufw; then echo missing
  elif ufw status 2>/dev/null | grep -q '^Status: active'; then echo active
  else echo inactive; fi
}

# make_backup DIR: copy every managed system file (or record it as absent).
make_backup() {
  local dir=$1 p state
  state=$(ufw_state)
  if (( dry )); then echo "[dry-run] back up $(managed_paths | tr '\n' ' ')and ufw files ($state) to $dir"; return 0; fi
  mkdir -p "$dir/files"; chmod 700 "$backup_root" "$dir"
  {
    echo "# created $(date -u +%FT%TZ) by ${SUDO_USER:-$(id -un)}; server_name=$server_name app_dir=$app_dir"
    echo "ufw $state"
    while read -r p; do
      if [[ -e "$p" || -L "$p" ]]; then
        mkdir -p "$dir/files$(dirname "$p")"; cp -a "$p" "$dir/files$p"; echo "present $p"
      else
        echo "absent $p"
      fi
    done < <(managed_paths; [[ "$state" == missing ]] || printf '%s\n' "${ufw_files[@]}")
  } > "$dir/manifest"
  echo "backup $dir"
}

restore_backup() {
  local dir=$1 kind p
  [[ -f "$dir/manifest" ]] || die "no manifest in $dir"
  while read -r kind p; do
    case "$kind" in
      present) run rm -f "$p"; run mkdir -p "$(dirname "$p")"; run cp -a "$dir/files$p" "$p" ;;
      absent) if [[ -e "$p" || -L "$p" ]]; then run rm -f "$p"; fi ;;
    esac
  done < "$dir/manifest"
  if have systemctl; then run systemctl daemon-reload; fi
  if have nginx; then
    run nginx -t
    if systemctl is-active --quiet nginx 2>/dev/null; then run systemctl reload nginx; fi
  fi
  if have ufw; then
    case "$(awk '$1 == "ufw" { print $2 }' "$dir/manifest")" in
      active) run ufw reload ;;
      *) run ufw --force disable ;;
    esac
  fi
}

latest_backup() { find "$backup_root" -mindepth 1 -maxdepth 1 -type d -name '2*' 2>/dev/null | sort | tail -1; }

# ---------- install steps ----------------------------------------------------

preflight() {
  if (( ! dry )); then
    have apt-get || die "this installer targets Ubuntu (apt-get not found)"
    for c in docker systemctl runuser install; do have "$c" || die "missing command: $c (run scripts/ubuntu-bootstrap.sh first)"; done
    docker compose version >/dev/null || die "docker compose v2 is required"
  fi
  [[ -f "$repo/infra/systemd/fraudshield.service" && -f "$repo/infra/nginx/fraudshield.conf" ]] || die "templates missing in $repo/infra"
  local d found=0
  for d in "$source_dir" "$app_dir"; do
    [[ -f "$d/ml/artifacts/lightgbm_v1.json" && -f "$d/ml/artifacts/lightgbm_v1.txt" ]] && found=1
  done
  (( found )) || die "LightGBM artifacts missing: put ml/artifacts/lightgbm_v1.{json,txt} in $source_dir (release handoff)"
  local bind; bind=$(cfg_get WEB_BIND_ADDRESS)
  [[ "$bind" == 127.* ]] || die "WEB_BIND_ADDRESS=$bind: keep containers on loopback; Docker-published ports bypass ufw"
}

ensure_user() {
  if getent passwd "$service_user" >/dev/null 2>&1; then
    echo "user $service_user exists"
  else
    run useradd --system --user-group --home-dir "$service_home" --create-home --shell /usr/sbin/nologin \
      --comment "FraudShield demo service" "$service_user"
  fi
  if id -nG "$service_user" 2>/dev/null | tr ' ' '\n' | grep -qx docker; then
    echo "user $service_user already in group docker"
  else
    run usermod -aG docker "$service_user"
  fi
  run install -d -m 0750 -o "$service_user" -g "$service_user" "$service_home"
}

sync_app() {
  if [[ "$(cd "$source_dir" && pwd -P)" == "$( (cd "$app_dir" 2>/dev/null && pwd -P) || echo none)" ]]; then
    echo "source is the app dir; not copying"; return 0
  fi
  run install -d -m 0750 "$app_dir"
  if [[ -d "$source_dir/.git" ]] && have git; then
    local git=(git -c "safe.directory=$source_dir" -C "$source_dir")
    note "copy committed files of $source_dir (HEAD $("${git[@]}" rev-parse --short HEAD)) to $app_dir"
    if (( dry )); then echo "[dry-run] git -C $source_dir archive HEAD | tar -x -C $app_dir"
    else "${git[@]}" archive --format=tar HEAD | tar -x -C "$app_dir"; fi
  else
    note "copy $source_dir to $app_dir (no git; excluding data, node_modules, env files)"
    if (( dry )); then echo "[dry-run] tar -c ... | tar -x -C $app_dir"
    else
      tar -C "$source_dir" --exclude=./.git --exclude=./node_modules --exclude=./data/raw --exclude=./data/processed \
        --exclude=./outputs --exclude='./infra/.env*' --exclude=./infra/config-backups -cf - . | tar -x -C "$app_dir"
    fi
  fi
  local f
  for f in ml/artifacts/lightgbm_v1.json ml/artifacts/lightgbm_v1.txt; do
    if [[ -f "$source_dir/$f" ]] && ! cmp -s "$source_dir/$f" "$app_dir/$f" 2>/dev/null; then
      run install -D -m 0644 "$source_dir/$f" "$app_dir/$f"
    fi
  done
  # Reuse the existing database credential: the fraud-api_fraud-db volume only accepts it.
  for f in infra/.env.api infra/.env.demo; do
    if [[ -f "$source_dir/$f" && ! -f "$app_dir/$f" ]]; then
      run install -m 0600 "$source_dir/$f" "$app_dir/$f"
    fi
  done
}

fix_permissions() {
  note "permissions: code root:$service_user read-only, infra/ and env files owned by $service_user"
  if (( dry )); then
    echo "[dry-run] chown -R root:$service_user $app_dir; chmod -R u=rwX,g=rX,o= $app_dir"
    echo "[dry-run] $app_dir/infra -> $service_user 0750; infra/.env.* -> 0600; ml/artifacts -> 0755/0644"
    return 0
  fi
  chown -R "root:$service_user" "$app_dir"
  chmod -R u=rwX,g=rX,o= "$app_dir"
  chown "$service_user:$service_user" "$app_dir/infra"; chmod 0750 "$app_dir/infra"
  local f
  for f in "$app_dir"/infra/.env.api "$app_dir"/infra/.env.demo; do
    [[ -f "$f" ]] && { chown "$service_user:$service_user" "$f"; chmod 0600 "$f"; }
  done
  if [[ -d "$app_dir/infra/config-backups" ]]; then
    chown -R "$service_user:$service_user" "$app_dir/infra/config-backups"
    chmod -R u=rwX,go= "$app_dir/infra/config-backups"
  fi
  # Bind-mounted read-only into the API container (uid 10001), so world-readable.
  chmod 0755 "$app_dir/ml/artifacts"
  find "$app_dir/ml/artifacts" -type f -exec chmod 0644 {} +
}

init_env() {
  if [[ -f "$app_dir/infra/.env.api" && -f "$app_dir/infra/.env.demo" ]]; then echo "env files present"; return 0; fi
  note "create env files (random database password, demo thresholds)"
  if (( dry )); then echo "[dry-run] runuser -u $service_user -- bash scripts/demo-service.sh init"; return 0; fi
  (cd "$app_dir" && as_service bash scripts/demo-service.sh init)
}

# Point the browser at the Nginx origin and allow it in the API origin check (DEC-022 script).
configure_origin() {
  local origin="http://$server_name" origins changes=()
  [[ "$(cfg_get PUBLIC_API_URL)" == "$origin" ]] || changes+=("PUBLIC_API_URL=$origin")
  origins=$(cfg_get WEB_ORIGINS)
  [[ ",$origins," == *",$origin,"* ]] || changes+=("WEB_ORIGINS=$origins,$origin")
  if (( ${#changes[@]} == 0 )); then echo "PUBLIC_API_URL/WEB_ORIGINS already use $origin"; return 0; fi
  if (( dry )); then echo "[dry-run] fraudshield-config.sh set ${changes[*]}"; return 0; fi
  (cd "$app_dir" && as_service bash scripts/fraudshield-config.sh set "${changes[@]}")
}

setup_nginx() {
  if ! have nginx; then run apt-get install -y nginx; fi
  local tmp; tmp=$(mktemp); render_nginx > "$tmp"
  install_file "$tmp" "$site_avail"; rm -f "$tmp"
  if [[ "$(readlink "$site_enabled" 2>/dev/null)" != "$site_avail" ]]; then run ln -sfn "$site_avail" "$site_enabled"; fi
  # Ubuntu's default site is also default_server on :80; it is in the backup.
  if [[ -e "$default_site" || -L "$default_site" ]]; then run rm -f "$default_site"; fi
  if (( dry )); then echo "[dry-run] nginx -t && systemctl enable nginx && systemctl reload-or-restart nginx"; return 0; fi
  nginx -t || { echo "nginx -t failed; restoring backup $backup_dir" >&2; restore_backup "$backup_dir"; exit 1; }
  systemctl enable nginx
  systemctl reload-or-restart nginx
}

api_network=fraud-api_default
# Nginx reaches the API through docker-proxy, so the API sees the network gateway as
# the peer. Trust X-Forwarded-For from that address only (never '*'); the reload/start
# below recreates the API with it. Derived at install time: it differs per host.
docker_gateway() {
  docker network inspect "$api_network" --format '{{range .IPAM.Config}}{{.Gateway}} {{end}}' 2>/dev/null \
    | tr ' ' '\n' | grep -E '^[0-9]+(\.[0-9]+){3}$' | head -1
}
configure_proxy_trust() {
  local gw; gw=$(docker_gateway || true)
  if [[ -z "$gw" ]]; then
    echo "warning: no IPv4 gateway for $api_network; API keeps trusting 127.0.0.1 only (login buckets shared)" >&2
    return 0
  fi
  if [[ "$(cfg_get FORWARDED_ALLOW_IPS)" == "$gw" ]]; then echo "FORWARDED_ALLOW_IPS already $gw"; return 0; fi
  (cd "$app_dir" && as_service bash scripts/fraudshield-config.sh set "FORWARDED_ALLOW_IPS=$gw")
}

setup_systemd() {
  local tmp; tmp=$(mktemp); render_unit > "$tmp"
  install_file "$tmp" "$unit_path"; rm -f "$tmp"
  if (( dry )); then
    echo "[dry-run] systemd-analyze verify $unit_path; systemctl daemon-reload"
    echo "[dry-run] runuser -u $service_user -- bash scripts/demo-service.sh up   # build images, first start"
    echo "[dry-run] fraudshield-config.sh set FORWARDED_ALLOW_IPS=<gateway of Docker network $api_network>"
    echo "[dry-run] systemctl enable $unit_name; systemctl start (or reload if active)"
    return 0
  fi
  systemd-analyze verify "$unit_path" || echo "warning: systemd-analyze reported issues (see above)" >&2
  systemctl daemon-reload
  note "build images and start the stack as $service_user (may take several minutes)"
  (cd "$app_dir" && as_service bash scripts/demo-service.sh up)
  configure_proxy_trust
  systemctl enable "$unit_name"
  if systemctl is-active --quiet "$unit_name"; then systemctl reload "$unit_name"; else systemctl start "$unit_name"; fi
}

detect_ssh_port() {
  local port=$ssh_port
  [[ -n "$port" ]] || port=$(sshd -T 2>/dev/null | awk '$1 == "port" { print $2; exit }' || true)
  echo "${port:-22}"
}

setup_ufw() {
  (( use_ufw )) || { echo "skipping ufw (--no-ufw)"; return 0; }
  if ! have ufw; then run apt-get install -y ufw; fi
  local port from=()
  port=$(detect_ssh_port)
  [[ -n "$allow_from" ]] && from=(from "$allow_from" to any)
  note "ufw: deny incoming; allow SSH $port/tcp (rate limited) and HTTP 80/tcp${allow_from:+ from $allow_from}"
  # SSH rule goes in before enable so the current session is not cut off.
  run ufw default deny incoming
  run ufw default allow outgoing
  if [[ -n "$allow_from" ]]; then
    run ufw limit "${from[@]}" port "$port" proto tcp comment 'FraudShield SSH'
    run ufw allow "${from[@]}" port 80 proto tcp comment 'FraudShield Nginx HTTP'
  else
    run ufw limit "$port/tcp" comment 'FraudShield SSH'
    run ufw allow 80/tcp comment 'FraudShield Nginx HTTP'
  fi
  run ufw --force enable
}

on_install_exit() {
  local rc=$?
  (( rc == 0 )) && return 0
  echo "install failed (exit $rc); system files saved in $backup_dir." >&2
  echo "Undo: sudo bash scripts/fraudshield-host.sh rollback $(basename "$backup_dir") (or: uninstall)" >&2
}

cmd_install() {
  require_root; default_server_name; preflight
  note "install FraudShield host service: server_name=$server_name app_dir=$app_dir user=$service_user$( (( dry )) && echo ' (dry run)')"
  if [[ -d "$backup_root/pre-install" ]]; then backup_dir=$backup_root/$(date -u +%Y%m%dT%H%M%SZ)-$$
  else backup_dir=$backup_root/pre-install; fi
  make_backup "$backup_dir"
  (( dry )) || trap on_install_exit EXIT
  ensure_user
  sync_app
  fix_permissions
  init_env
  configure_origin
  setup_nginx
  setup_systemd
  setup_ufw
  trap - EXIT
  if (( dry )); then echo "dry run: nothing was changed"; return 0; fi
  note "done. Open http://$server_name/ ; run: sudo bash $app_dir/scripts/fraudshield-host.sh verify"
}

# ---------- verify / rollback / uninstall ------------------------------------

cmd_verify() {
  default_server_name
  local failed=0 web api
  web=$(cfg_get WEB_PORT); api=$(cfg_get API_PORT)
  check() { local name=$1; shift; if "$@" >/dev/null 2>&1; then echo "PASS $name"; else echo "FAIL $name"; failed=1; fi; }
  local ssh; ssh=$(detect_ssh_port)
  # Key must decode to exactly 16 bytes (RFC 6455); this is the RFC sample nonce.
  ws_upgrade() { # nginx must pass the Upgrade through: FastAPI answers 101, then closes (no session)
    { curl -sS -i --max-time 3 -H 'Connection: Upgrade' -H 'Upgrade: websocket' -H 'Sec-WebSocket-Version: 13' \
      -H 'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==' http://127.0.0.1/ws/events 2>/dev/null || true; } | head -1 | grep -q ' 101 '
  }
  ufw_only_needed() { # active, and every ALLOW/LIMIT rule is for the SSH port or 80
    local status; status=$(ufw status) || return 1
    grep -q '^Status: active' <<<"$status" || return 1
    ! awk '/ ALLOW | LIMIT / { print $1 }' <<<"$status" | grep -Evq "^($ssh|80)(/tcp)?$"
  }
  # MLflow 5050, Prometheus 9090, Grafana 3300 (MLOPS-02/03) must never be public either.
  loopback_only() { ! ss -lntH | awk '{ print $4 }' | grep -Eq "^(0\.0\.0\.0|\*|\[::\]):($web|$api|5050|9090|3300)$"; }
  metrics_hidden() { # Prometheus text must not leak through Nginx
    local code; code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1/metrics) || return 1
    [[ "$code" == 403 || "$code" == 404 ]]
  }
  owner_mode() { [[ "$(stat -c '%U %a' "$1")" == "$2" ]]; }
  nologin() { [[ "$(getent passwd "$service_user" | cut -d: -f7)" == */nologin ]]; }

  check "systemd unit enabled at boot" systemctl is-enabled --quiet "$unit_name"
  check "systemd unit active" systemctl is-active --quiet "$unit_name"
  check "nginx enabled and active" bash -c "systemctl is-enabled --quiet nginx && systemctl is-active --quiet nginx"
  check "nginx -t" nginx -t
  check "dashboard via nginx (GET /)" curl -fsS --max-time 5 -o /dev/null http://127.0.0.1/
  check "web config via nginx (GET /api/config)" bash -c "curl -fsS --max-time 5 http://127.0.0.1/api/config | grep -q apiUrl"
  check "API ready via nginx (GET /health/ready)" curl -fsS --max-time 5 -o /dev/null http://127.0.0.1/health/ready
  check "WebSocket upgrade via nginx (101 on /ws/events)" ws_upgrade
  check "web :$web, API :$api, MLflow 5050, Prometheus 9090, Grafana 3300 not public" loopback_only
  check "GET /metrics via nginx is 403/404" metrics_hidden
  proxy_trust() { local gw; gw=$(docker_gateway) && [[ -n "$gw" && "$(cfg_get FORWARDED_ALLOW_IPS)" == "$gw" ]]; }
  check "API trusts X-Forwarded-For only from the Docker gateway" proxy_trust
  check "ufw active, only SSH $ssh and HTTP 80 allowed" ufw_only_needed
  check "service user $service_user has no login shell" nologin
  check "infra/.env.api is $service_user 600" owner_mode "$app_dir/infra/.env.api" "$service_user 600"
  check "infra/.env.demo is $service_user 600" owner_mode "$app_dir/infra/.env.demo" "$service_user 600"
  check "app dir is root 750" owner_mode "$app_dir" "root 750"
  echo "--- evidence"
  systemctl --no-pager --lines=0 status "$unit_name" 2>/dev/null | head -5 || true
  ufw status verbose 2>/dev/null || true
  ls -ld "$app_dir" "$app_dir/infra" "$app_dir/ml/artifacts" 2>/dev/null || true
  ls -l "$app_dir"/infra/.env.* 2>/dev/null || true
  id "$service_user" 2>/dev/null || true
  if (( failed )); then echo "Some checks failed"; return 1; fi
  echo "All checks passed"
}

cmd_rollback() {
  local id=${1:-}
  require_root
  if [[ -z "$id" ]]; then id=$(basename "$(latest_backup)" 2>/dev/null || true); fi
  [[ -n "$id" && "$id" != . && -d "$backup_root/$id" ]] || die "no timestamped backup found; use 'uninstall' to return to the pre-install state"
  note "restore $backup_root/$id"
  restore_backup "$backup_root/$id"
  if [[ -f "$unit_path" ]] && systemctl is-active --quiet "$unit_name" 2>/dev/null; then run systemctl reload "$unit_name"; fi
  echo "Restored. App env changes are rolled back separately: bash scripts/fraudshield-config.sh rollback"
}

cmd_uninstall() {
  require_root
  local pre=$backup_root/pre-install
  [[ -d "$pre" ]] || die "no pre-install backup in $backup_root; nothing to undo"
  note "stop and disable $unit_name, restore pre-install unit/Nginx/ufw state"
  if [[ -f "$unit_path" ]]; then run systemctl disable --now "$unit_name"; fi
  restore_backup "$pre"
  if (( ! dry )); then mv "$pre" "$backup_root/pre-install.restored-$(date -u +%Y%m%dT%H%M%SZ)"; fi
  cat <<EOF
Uninstalled. Kept on purpose (remove manually only if you are sure):
  app dir and env files: $app_dir   (infra/.env.api matches the database volume)
  user/group:            sudo userdel $service_user
  database volume:       docker volume ls | grep fraud-db
  nginx/ufw packages stay installed.
EOF
}

cmd_history() {
  [[ -d "$backup_root" ]] || { echo "no backups in $backup_root"; return 0; }
  local d
  for d in "$backup_root"/*/; do
    [[ -f "$d/manifest" ]] || continue
    printf '%s  %s\n' "$(basename "$d")" "$(head -1 "$d/manifest" | sed 's/^# //')"
  done
}

cmd_render() {
  local out=${1:?render needs an output directory}; shift
  parse_options "$@"; default_server_name
  mkdir -p "$out"
  render_unit > "$out/$unit_name"
  render_nginx > "$out/fraudshield.conf"
  echo "rendered $out/$unit_name and $out/fraudshield.conf (server_name=$server_name)"
}

cmd=${1:-help}; (( $# )) && shift
case "$cmd" in
  install) parse_options "$@"; cmd_install ;;
  verify) parse_options "$@"; cmd_verify ;;
  rollback) id=""; [[ "${1:-}" != --* && -n "${1:-}" ]] && { id=$1; shift; }; parse_options "$@"; cmd_rollback "$id" ;;
  uninstall) parse_options "$@"; cmd_uninstall ;;
  history) cmd_history ;;
  render) cmd_render "$@" ;;
  -h|--help|help) usage ;;
  *) usage >&2; exit 2 ;;
esac
