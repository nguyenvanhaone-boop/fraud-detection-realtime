# Reproduce the Linux MVP demo

## Requirements

Ubuntu 24.04 ARM64/x86_64, Docker + Compose, working DNS and synchronized time.
Run `timedatectl status` before builds: a VM resumed with an old clock can reject
Docker Hub certificates. Use sudo for Docker if your account requires it.
Do not change socket permissions. Keep credentials, data and model files out of Git.

Copy the source and the verified `ml/artifacts/lightgbm_v1.json` and `.txt` pair.
Model training/reproduction is documented in `ml/README.md`; a missing or modified
artifact deliberately prevents startup. The PaySim CSV is not needed for inference.
For the source/model archives and checksum verification, see
[release handoff](RELEASE_HANDOFF.md).

## Start

```bash
bash scripts/demo-service.sh init
# Read infra/.env.demo. These thresholds are illustrative demo policy.
# For browsing inside Ubuntu use PUBLIC_API_URL=http://127.0.0.1:8000 instead.
bash scripts/demo-service.sh up
bash scripts/demo-service.sh ps
bash scripts/api-service.sh create-user analyst analyst
```

`init` preserves existing files. Never replace `.env.api` when retaining the DB
volume: its password must match PostgreSQL. The demo script builds both images
before recreating services. It preserves the existing `fraud-api` DB volume and
`infra` web Compose project names. No public ports are exposed.

From Mac, forward both services (keep the terminal open):

```bash
ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
  -L 127.0.0.1:3100:127.0.0.1:3000 \
  -L 127.0.0.1:8100:127.0.0.1:8000 USER@UBUNTU_HOST
```

Replace `USER@UBUNTU_HOST` with your Ubuntu SSH destination. On the existing
Mac setup, the configured alias is `ubuntu-vku`.

Open `http://127.0.0.1:3100`, log in with an existing analyst account.
Use one hostname consistently; do not mix localhost and 127.0.0.1.

## Demonstrate

At step 350 send these synthetic examples through the transaction form:

| Type | Amount | Expected decision with the supplied artifact/demo thresholds |
|---|---:|---|
| PAYMENT | 100.00 | APPROVE |
| TRANSFER | 100.00 | REVIEW |
| CASH_OUT | 10000000.00 | BLOCK_SIMULATED |

Open Alerts, inspect TreeSHAP reasons, assign a review, resolve it with a note,
then verify Audit. Scores are ranking scores, not calibrated fraud probabilities.
The examples are artificial and do not measure model precision/recall.

```bash
bash scripts/demo-service.sh acceptance
```

Acceptance leaves 60 clearly prefixed synthetic transactions and one simulated
review, verifies 60 replays, decisions, alerts, feedback retry, audit and WebSocket
reconnect. It creates a temporary analyst, disables it and revokes its sessions on
exit. No password is printed. Run it only on the demo database. Timing is sequential
container-loopback HTTP (includes auth/model/DB); not a concurrent load test or
browser latency. `/metrics` separately shows the bounded server ingest window.

## Bounded concurrency and realtime check

```bash
bash scripts/demo-service.sh load-check
```

Run on the demo only. This requires the LightGBM demo policy, sends 80 synthetic
transactions with 8 concurrent clients, replays all 80, then races 8 identical
requests for a new ID (one 201, seven 200 with identical bodies). A changed payload
must return 409 and preserve the original. Three more transactions measure POST
start to appearance on an already open WebSocket. The script fails on request
errors or mismatches and reports timings through full response JSON decoding.

It uses a random temporary analyst, revokes its sessions and disables it on exit.
Only its exact transaction IDs are removed; any rows reviewed by an analyst are
retained with their audit history. Server latency samples and login-rate-limit
entries are not reset. Forced termination can prevent cleanup, so inspect the
reported run ID if interrupted. Never run under Python `-O` (assertions are checks).

This is a short closed-loop check (8 clients issue their next request after a
response), not sustained throughput, stress testing or a capacity guarantee.
Three WS samples do not estimate a percentile. See
[Ubuntu performance evidence](reports/2026-10-07-performance.md).

## Fresh database and reboot acceptance

```bash
bash scripts/demo-isolated-check.sh
```

This creates a separate Compose project with a temporary PostgreSQL database,
runs the 60-transaction acceptance, switches LightGBM -> baseline -> LightGBM,
and verifies stored transaction/feedback/audit fingerprints remain unchanged.
It removes temporary containers and the network on exit. The persistent Ubuntu
demo was also rebooted successfully: API, PostgreSQL and web returned healthy,
and 86 transactions, 3 feedback rows and 4 audit rows were preserved exactly.

## Rollback and recovery

Before deploying, save a source archive and a database dump with restricted access:

```bash
umask 077
docker compose --env-file infra/.env.api -f infra/compose.api.yaml \
  exec -T postgres pg_dump -U fraud -d fraud -Fc > fraud-backup.dump
bash scripts/demo-service.sh rollback
```

Rollback rebuilds baseline with decisions disabled; old LightGBM decisions and
audit remain readable and replayable. Restart the demo with `demo-service.sh up`.
Never use `down -v` for this workflow. Check `/health/ready`, stored transaction
counts and exact stored scores after a restart/rollback.

For VM resume issues, inspect `ip -4 addr`, `systemctl is-active NetworkManager
docker`, `timedatectl status`. Restore an inactive NetworkManager and synchronize
time before restarting Docker if its bridges lost addresses. A working route with
an immediate Mac `No route to host` also warrants checking macOS Local Network
permission for the invoking app; compare with an SSH attempt in Terminal first.
Do not repeatedly toggle Parallels Shared Network or hardcode a bridge number.

## Checks

For an independent source build, web smoke, 120-second paced demo load and
API restart fingerprints on a **separate** Compose project/database:

```bash
bash scripts/release-check.sh
```

Run on Ubuntu with Docker access and free loopback ports 18000/13000. Supply
the matching model JSON/TXT readable by UID 10001 (model files may use mode 644;
never apply that mode to credential files). The runner builds both images,
uses PostgreSQL tmpfs, saves reports under `outputs/fraud-release-*`, and removes
its containers/network on exit. No existing demo volume is used. A clean source
directory on the same VM is not proof of installation on a different clean host.

```bash
bash scripts/api-test.sh  # isolated PostgreSQL tmpfs, never the demo volume
npm run lint
npm run typecheck
npm test
.venv/bin/python -m pytest ml/tests -q
python3 -m unittest discover -s simulator/tests -q
```

Team contract/schema review, clean-machine deployment, VM reboot acceptance and
high-concurrency capacity testing are separate from a passing functional demo.
