# FraudShield — Slide Outline (English)

Status: DRAFT for DOC-02, waiting for team review. MLOPS-02 (MLflow) and
MLOPS-03 (Prometheus/Grafana) work and are verified on Docker Desktop (Mac).
OPS-05 (systemd/Nginx/ufw) is verified in an `ubuntu:24.04` container but not
yet accepted on a real Ubuntu VM — say so whenever slide 11 is shown. All three
are merged into `main` (PR #13, #14, #15; DEC-023/024/025 Proposed) and stay
DOING in `docs/TASKS.md` until the Ubuntu VM run; update slides 11–13 then.

Audience: course examiners and defense attendees (Topic 14 — Configure and
Deploy MLOps Services in Linux). Target length: 17 slides, ~15 minutes
including a 5-minute live demo. Speaker notes: [SCRIPT_EN.md](SCRIPT_EN.md).
Expected questions: [QA_EN.md](QA_EN.md).

Number sources (do not edit numbers without updating the source):

- Model metrics: `ml/reports/ml04_lightgbm.md`, `ml/reports/ml03_logistic_baseline.md`, DEC-017.
- Dataset facts: `ml/reports/eda_summary.md`, `ml/reports/ml02_temporal_preprocessing.md`, DEC-006.
- Demo thresholds: DEC-021, `docs/PROJECT_REPORT.md`.
- Performance: `docs/reports/2026-10-09-release-check.md`, `2026-10-24-capacity.md`,
  `2026-11-04-release-check.md`, `2026-11-09-wsl-check.md`.
- Test counts: full suite re-run 2026-11-22 on this branch after merging `main` `c08e04c`
  (all of MLOPS-01/02/03 and OPS-05; QA session, MacBook arm64, Docker Desktop), recorded
  in the DOC-02 entry of `docs/HANDOFF.md`; GitHub CI (Ubuntu) passed on PR #15.
- Config script: `scripts/fraudshield-config.sh`, DEC-022, `docs/LINUX.md`.
- MLflow: DEC-023, `infra/compose.mlflow.yaml`, `scripts/mlflow-service.sh`, MLOPS-02
  HANDOFF entry (PR #13).
- Monitoring: DEC-024, `infra/compose.monitoring.yaml`,
  `infra/monitoring/grafana/dashboards/fraudshield-api.json`, `scripts/monitoring-service.sh`,
  MLOPS-03 HANDOFF entry (PR #14).
- Host service: DEC-025, `infra/systemd/fraudshield.service`, `infra/nginx/fraudshield.conf`,
  `docs/HOST_SERVICE.md`, `scripts/fraudshield-host.sh`, OPS-05 HANDOFF entry
  (PR #15).
- Demo decisions at step 350 (LightGBM scores measured 2026-11-22 with the locked
  artifact): PAYMENT 100 → 0.000005, TRANSFER 100 → 0.028975, CASH_OUT 10,000,000 → 0.935456.

---

## Slide 1 — FraudShield: Near-Real-Time Fraud Detection on Linux

- Course project, Topic 14: Configure and Deploy MLOps Services in Linux
- Synthetic/public data only — no real customers, no real banks, no real money blocked
- Team of 4: Leader/Integration · AI/Data · Backend/Realtime · Linux/MLOps/Graph
- Release `v1.0.0` (MVP frozen 2026-11-04)

Visual: product name + dashboard screenshot (Overview page) with the "Demo mode" chip visible.

---

## Slide 2 — Problem and Goals

- Fraud is rare (0.13% of PaySim rows) but costly; analysts cannot review everything
- Goal: score every incoming transaction, rank risk 0–100, surface alerts fast
- Explain *why* a transaction was flagged; record who decided what (audit)
- Run the whole stack reproducibly on Ubuntu 24.04 with Docker Compose
- Outcomes: `APPROVE`, `REVIEW`, `BLOCK_SIMULATED` (label only, no real block)

Visual: simple funnel "all transactions → scored → alerts → analyst decision".

---

## Slide 3 — Data: PaySim (Public, Synthetic) + Simulated Demo Traffic

- PaySim (Kaggle): 6,362,620 rows, 8,213 fraud (0.1291%), steps 1–743 (1 step = 1 simulated hour)
- Fraud appears only in `TRANSFER` (0.77%) and `CASH_OUT` (0.18%) in PaySim
- Demo traffic comes from our simulator (`synthetic-v1`) and a demo form — not real users
- Runtime payload is only `transaction_id`, `step`, `type`, `amount`; **no IP, device or
  location signals are used** — any such signal shown in future must be generated and labelled *simulated*
- Dataset (~494 MB) and model artifacts are not committed to Git

Visual: `ml/reports/figures/01_class_distribution.png` + `03_fraud_rate_by_type.png`.

---

## Slide 4 — System Architecture (Implemented vs. Target)

- **Implemented (v1.0.0):** simulator / demo form → FastAPI (auth) → LightGBM + demo policy → PostgreSQL
- Dashboard reads REST and a WebSocket snapshot stream (every 2 s) with auto-reconnect
- Synchronous scoring by design (DEC-004): simplest end-to-end flow first
- **Target / follow-up:** Redis Streams + separate scoring worker (RT-01, not deployed)
- Ops layer: MLflow tracking/registry, Prometheus + Grafana, systemd + Nginx + ufw on the host

Visual: two-row diagram — solid boxes for the implemented path plus MLflow, Prometheus/Grafana and Nginx/systemd; dashed boxes only for Redis/worker.

---

## Slide 5 — Data Pipeline and Time-Based Split

- Split by time, never random, never cutting a `step` in half (DEC-006)
- Train steps 1–323 (4,463,587 rows) · Validation 324–377 (943,289) · Test 378–718 (955,448)
- Steps 719–743: 296/296 fraud (legit stream ends at 718) → kept as a separate stress slice
- Preprocessing fitted on train only; stateless features: log amount, cyclic hour/weekday, one-hot type
- Leakage guard: `isFraud` is label only; `isFlaggedFraud`, balances and account IDs excluded

Visual: horizontal timeline 1 → 743 with the four colored segments; `04_fraud_rate_over_time.png` as inset.

---

## Slide 6 — Model and Metrics (Accuracy is not our metric)

- Baseline Logistic Regression vs. main model LightGBM v1 (154 trees, 7 leaves)
- PR-AUC — LightGBM: validation **0.3401**, test **0.2385**; baseline test 0.1105 (2.16× lift)
- Operating (review) threshold `0.0011758743`, chosen on validation for recall ≥ 80%
- Test at that threshold: Precision **2.50%**, Recall **83.95%**, F1 **0.0486**, alert rate 13.05%
- Confusion matrix (test): TN 830,140 · FP 121,594 · FN 596 · TP 3,118

Visual: 2×2 confusion matrix + small table (Split | PR-AUC | Precision | Recall | F1).
Footnote: score is an *uncalibrated ranking score*, not a probability. Block cutoff 0.5 is an
illustrative demo value and has not been evaluated offline; we report metrics only at the validated review threshold.

---

## Slide 7 — Realtime Flow and WebSocket

- `POST /api/transactions`: authenticate → validate → score → policy → persist, in one request
- Idempotent by `transaction_id`: same payload replays the stored result, different payload → `409`
- `/ws/events`: authenticated WebSocket, snapshot every 2 s, origin guard
- Client keeps last snapshot, reconnects with backoff and falls back to polling
- Measured server ingest p95 ≈ 14 ms (release check 2026-11-04, sequential acceptance)

Visual: sequence diagram Simulator → API → Model → PostgreSQL → WS → Browser.

---

## Slide 8 — Analyst Workflow and Explainability

- Alert queue sorted by risk; tabs per decision (`REVIEW`, `BLOCK_SIMULATED`)
- Investigation page: risk score meter with review/block marks + top-3 TreeSHAP reason codes
- TreeSHAP = relative contribution to the ranking score, **not** causation
- Claim → `INVESTIGATING` → `RESOLVED` with `FRAUD` / `LEGITIMATE` + note
- Optimistic locking (`expected_version`) + request UUID; immutable audit log (before → after, verified actor)

Visual: screenshot of the investigation page (score meter + TreeSHAP bars + feedback panel).

---

## Slide 9 — Linux Operations: Compose, Scripts, Healthchecks, Backup/Rollback

- Docker Compose stack: PostgreSQL 16 + FastAPI (LightGBM target) + Node web; loopback-only ports
- Shell automation: `demo-service.sh {init|up|ps|logs|rollback}`, `api-service.sh`, `web-service.sh`;
  parameter changes go through `fraudshield-config.sh` (next slide)
- Healthchecks: `/health/live`, `/health/ready` (reports model `paysim-lightgbm-v1`); `--wait` on start
- Backup: `pg_dump -Fc` with `umask 077`; rollback rebuilds baseline model, stored data untouched
- Credentials generated into `infra/.env.api` (mode 600, Git-ignored); containers run as non-root

Visual: terminal screenshot of `demo-service.sh ps` (all healthy) + `curl /health/ready`.

---

## Slide 10 — Changing Service Parameters: `fraudshield-config.sh`

- One script to change service configuration safely (MLOPS-01, DEC-022): `show`, `get`, `set`, `validate`, `history`, `rollback`
- Fixed allow-list of keys: review/block thresholds, `API_PORT`, `WEB_PORT`, `WEB_BIND_ADDRESS`, `PUBLIC_API_URL`, `WEB_ORIGINS`
- Every `set` validates type/range and cross-rules (block > review, ports differ), supports `--dry-run`
- Lock → backup of both env files to `infra/config-backups/<id>/` (mode 700) → atomic write (mode 600) → change log with user, old and new value
- `--apply` recreates only the affected container and checks health; `rollback --apply` restores the last backup; `POSTGRES_PASSWORD` is never shown or changed

Visual: terminal capture of `show` → `set --dry-run` → `set --apply` (health OK) → `history` → `rollback --apply`.
Footnote: tested by `scripts/test-fraudshield-config.sh`, 34/34 pass (also in CI).
Note: changing the threshold this way only affects the local, Git-ignored config; repo defaults change only via a new decision (DEC-021/022).

---

## Slide 11 — Host Services: systemd, Nginx, ufw

- systemd unit `fraudshield.service` (`/etc/systemd/system/`) starts PostgreSQL + API + web at boot, runs as system user `fraudshield` (nologin) from `/opt/fraudshield`, with systemd hardening
- Nginx on port 80 = one origin; allowlist `/api/`, `/health/`, `/ws/events` (WebSocket upgrade) → API, `/` → web; `/metrics` → 404; plain HTTP (no domain/TLS)
- Login brute-force guard: Nginx `limit_req` 5 req/min, burst 5 → HTTP 429 per real client IP
- ufw: deny incoming; only SSH (`limit`) and 80/tcp open; web 3000, API 8000, MLflow 5050, Prometheus 9090, Grafana 3300 stay on 127.0.0.1 (SSH tunnel)
- `fraudshield-host.sh install --dry-run | install | verify | rollback | uninstall`, backups in `/var/backups/fraudshield/`; tests 42/42 in an `ubuntu:24.04` container — **real-VM install and reboot test not yet accepted**

Visual: network diagram (Internet → ufw :22/:80 → Nginx → 127.0.0.1 services); `[TBD: screenshot of systemctl status fraudshield + ufw status verbose from the real VM]`.

---

## Slide 12 — MLOps: MLflow Tracking and Model Registry

- MLflow 3.15.2 in its own Compose project, backend store PostgreSQL 16 (separate from the app DB), artifact volume; bound to `127.0.0.1:5050`
- Experiment `fraudshield-paysim`; runs `logistic_baseline_v1-*` and `lightgbm_v1-*` with suffix `-trained` (training script) or `-imported` (locked artifact)
- Logged: PR-AUC, precision, recall, F1, alert rate, confusion matrix per temporal split — no accuracy
- Registry `lightgbm_v1` v1 and v2, both tagged `model_sha256` `E0B19BF1…AEEE9` = the file the API serves; re-training reproduced PR-AUC 0.3401 / 0.2385
- No authentication in MLflow → loopback + SSH tunnel only, never exposed via Nginx/ufw (DEC-023); API still loads from `ml/artifacts`, not from the registry

Visual: `[TBD: capture at rehearsal — MLflow run comparison (LR vs LightGBM, metric test_average_precision_pr_auc) and the lightgbm_v1 versions page with tag model_sha256]`.

---

## Slide 13 — Monitoring: Prometheus and Grafana

- API exposes `GET /metrics` (Prometheus text, aggregates only — no transaction IDs or usernames); `/api/metrics` JSON unchanged
- Key metrics: `fraud_api_ingest_duration_seconds` (histogram), `fraud_api_transactions_scored_total{decision,scoring_mode}`, `fraud_api_http_requests_total`, `fraud_api_model_info`
- Prometheus 3.5.0 (`127.0.0.1:9090`) scrapes API, node-exporter and itself every 5 s; lifecycle API disabled
- Grafana 12.1.0 (`127.0.0.1:3300`), provisioned dashboard "FraudShield API - Monitoring (demo)": 11 panels in 3 rows, refresh 5 s — ingest p95, throughput, alert rate, decisions, p95 per route, CPU/RAM
- Admin password generated by `monitoring-service.sh init` (mode 600, no default password); `/metrics` blocked by Nginx

Visual: `[TBD: capture at rehearsal — Grafana dashboard "FraudShield API - Monitoring (demo)" while the simulator sends traffic, last 15 minutes]`.

---

## Slide 14 — Testing and Performance Evidence

- Full suite re-run 2026-11-22 on merged `main` (all MLOps modules): API 114 + 48 subtests · ML 134 · simulator 24 · web lint/typecheck/build/render — all pass; same suites in GitHub CI (Ubuntu)
- Ops scripts: config script 34/34 (bash 3.2 + Ubuntu CI); host install script 42/42 (`ubuntu:24.04` container)
- Ubuntu VM sustained load: 120 s, 8 clients → 4,744 created, 0 errors, 39.5 tx/s, p95 91.46 ms
- Capacity step-load (Mac/Docker): best ~130 tx/s at 4 clients (p95 40 ms); 32 clients p95 346 ms, 0 errors
- Independent run on WSL2 (BauThai04): release-check PASS; soak 4 × 1,000 tx, 0 errors; restart/reboot fingerprints identical

Visual: bar/line chart from `docs/reports/2026-10-24-capacity.md` (clients vs. tx/s and p95).

---

## Slide 15 — Live Demo Plan

- Start: `demo-service.sh up` → `/health/ready` = ready, model `paysim-lightgbm-v1`
- Send 3 demo transactions at step 350: PAYMENT 100 → `APPROVE`; TRANSFER 100 → `REVIEW`; CASH_OUT 10,000,000 → `BLOCK_SIMULATED`
- Open the alert → TreeSHAP reasons → claim → resolve as FRAUD with a note
- Show audit log entry, the Model Evaluation page (test tab), then MLflow registry + Grafana (30 s)
- Config change live: `fraudshield-config.sh show` → `set --dry-run` → `set --apply DEMO_REVIEW_THRESHOLD=0.05` → (optional: TRANSFER 100 again → `APPROVE`) → `rollback --apply`

Visual: numbered checklist; the three example rows as a small table.
Fallback: stored run `acceptance-6b6d392f8453` if the live stack fails (said out loud).

---

## Slide 16 — Limitations and Future Work

- Score is uncalibrated; block cutoff 0.5 is illustrative, not a business policy
- Precision at 80% recall is low (2.5% on test) → high review volume; needs cost-based threshold
- Test split was viewed during early experiments (DEC-017) → need a fresh holdout
- Synchronous single-process API saturates ~95–130 tx/s → Redis Streams + workers
- Not done: real-VM acceptance of systemd/Nginx/ufw, clean-machine install (OPS-04), API loading from the MLflow registry, MLflow auth/HTTPS, long continuous soak, auto-retraining

Visual: two columns "Known limits" / "Next steps".

---

## Slide 17 — Team Roles and Q&A

- Nguyễn Văn Hảo (`nguyenvanhaone-boop`) — Leader: contract, simulator, integration, docs, release
- `BauThai04` — AI/Data: EDA, split, models, metrics, explainability, WSL2 verification
- `hiep-hiep186` — Backend/Realtime: API, PostgreSQL, WebSocket, alerts/feedback/audit
- `Hoanglv253` — Linux/MLOps/Graph: Docker/Compose, scripts, MLflow, monitoring, systemd/Nginx/ufw
- Thank you — questions?

Visual: four cards with GitHub avatars; `[TBD: full names of the three members for the slide]`.

Note: ML-01 to ML-05 were implemented by Hảo before the 4-person assignment; `ml/`
is now owned by BauThai04 (see `docs/TASKS.md`). Say this if asked who built what.
