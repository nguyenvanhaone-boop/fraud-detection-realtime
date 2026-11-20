# FraudShield — Slide Outline (English)

Status: DRAFT for DOC-02. Waiting for team review and an update after
MLOPS-02 (MLflow), MLOPS-03 (Prometheus/Grafana) and OPS-05
(systemd/Nginx/ufw) are finished. Items marked **(in progress)** are not yet
DONE in `docs/TASKS.md` and must not be presented as deployed.

Audience: course examiners and defense attendees (Topic 14 — Configure and
Deploy MLOps Services in Linux). Target length: 16 slides, ~15 minutes
including a ~4.5-minute live demo. Speaker notes: [SCRIPT_EN.md](SCRIPT_EN.md).
Expected questions: [QA_EN.md](QA_EN.md).

Number sources (do not edit numbers without updating the source):

- Model metrics: `ml/reports/ml04_lightgbm.md`, `ml/reports/ml03_logistic_baseline.md`, DEC-017.
- Dataset facts: `ml/reports/eda_summary.md`, `ml/reports/ml02_temporal_preprocessing.md`, DEC-006.
- Demo thresholds: DEC-021, `docs/PROJECT_REPORT.md`.
- Performance: `docs/reports/2026-10-09-release-check.md`, `2026-10-24-capacity.md`,
  `2026-11-04-release-check.md`, `2026-11-09-wsl-check.md`.
- Test counts: full suite re-run 2026-11-16 at commit `5e54fc7` (same counts as the
  2026-11-04 list in `docs/HANDOFF.md`) `[TBD: add a HANDOFF/report entry for the
  2026-11-16 re-run — reported by QA, not yet recorded in the repo]`; config-script
  tests 29/29 from the MLOPS-01 entry (2026-11-17) in `docs/HANDOFF.md` on `main`.
- Config script: `scripts/fraudshield-config.sh`, DEC-022, `docs/LINUX.md`.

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
- Ops layer: MLflow, Prometheus/Grafana, systemd/Nginx/ufw **(in progress)**

Visual: two-row diagram — solid boxes for implemented path, dashed boxes for Redis/worker/MLflow/monitoring.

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
illustrative demo value; its precision/recall: `[TBD: test precision/recall/F1 at block threshold 0.5 — not yet computed]`.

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
Footnote: tested by `scripts/test-fraudshield-config.sh`, 29/29 pass (also in CI).
Note: changing the threshold this way only affects the local, Git-ignored config; repo defaults change only via a new decision (DEC-021/022).

---

## Slide 11 — Host Services: systemd, Nginx, ufw (in progress)

- systemd unit to start the Compose stack on boot **(in progress)** — `[TBD: unit name and path from OPS-05]`
- Nginx reverse proxy in front of web/API **(in progress)** — `[TBD: server block, TLS yes/no, WebSocket upgrade config]`
- ufw default-deny, allow SSH + proxy port **(in progress)** — `[TBD: final ufw rule list]`
- Already verified without these: VM reboot kept 86 transactions, 3 feedback, 4 audit rows; services healthy again
- Remote access today: SSH tunnel (web 3100 / API 8100)

Visual: `[TBD: screenshot of systemctl status + ufw status verbose]`; until then, a network diagram (Internet → ufw → Nginx → Compose).

---

## Slide 12 — MLOps: MLflow and Prometheus/Grafana (in progress)

- Today: model versioning by SHA-256-checked artifact (`E0B19BF1…AEEE9`), fail-closed load
- MLflow tracking for baseline + LightGBM runs **(in progress)** — `[TBD: MLflow URL, run IDs, registered model name/version]`
- Prometheus scraping API metrics **(in progress)** — `[TBD: exported metric names, scrape interval]`
- Grafana dashboard: throughput, p95 latency, error rate, decisions **(in progress)** — `[TBD: screenshot]`
- Current metrics source: `GET /api/metrics` (offline model metrics + runtime p95)

Visual: `[TBD: MLflow run comparison screenshot]` and `[TBD: Grafana panel screenshot]`.

---

## Slide 13 — Testing and Performance Evidence

- Tests re-run 2026-11-16 (commit `5e54fc7`): API 111 + 48 subtests · ML 124 · simulator 24 · web lint/typecheck/build/render — all pass
- Config script tests: 29/29 pass (2026-11-17, bash 3.2 and Ubuntu CI)
- Ubuntu VM sustained load: 120 s, 8 clients → 4,744 created, 0 errors, 39.5 tx/s, p95 91.46 ms
- Capacity step-load (Mac/Docker): best ~130 tx/s at 4 clients (p95 40 ms); 32 clients p95 346 ms, 0 errors
- Independent run on WSL2 (BauThai04): release-check PASS; soak 4 × 1,000 tx, 0 errors, stable RAM
- Restart/reboot: stored-data fingerprints identical before and after

Visual: bar/line chart from `docs/reports/2026-10-24-capacity.md` (clients vs. tx/s and p95).

---

## Slide 14 — Live Demo Plan

- Start: `demo-service.sh up` → `/health/ready` = ready, model `paysim-lightgbm-v1`
- Send 3 demo transactions at step 350: PAYMENT 100 → `APPROVE`; TRANSFER 100 → `REVIEW`; CASH_OUT 10,000,000 → `BLOCK_SIMULATED`
- Open the alert → TreeSHAP reasons → claim → resolve as FRAUD with a note
- Show audit log entry, then the Model Evaluation page (test tab)
- Config change live: `fraudshield-config.sh show` → `set --dry-run` → `set --apply` → `rollback --apply`
- Fallback: stored run `acceptance-6b6d392f8453` if the live stack fails (said out loud)

Visual: numbered checklist; the three example rows as a small table.

---

## Slide 15 — Limitations and Future Work

- Score is uncalibrated; block cutoff 0.5 is illustrative, not a business policy
- Precision at 80% recall is low (2.5% on test) → high review volume; needs cost-based threshold
- Test split was viewed during early experiments (DEC-017) → need a fresh holdout
- Synchronous single-process API saturates ~95–130 tx/s → Redis Streams + workers
- Not done: clean-machine Ubuntu install (OPS-04), long continuous soak, auto-retraining, real security hardening

Visual: two columns "Known limits" / "Next steps".

---

## Slide 16 — Team Roles and Q&A

- Nguyễn Văn Hảo (`nguyenvanhaone-boop`) — Leader: contract, simulator, integration, docs, release
- `BauThai04` — AI/Data: EDA, split, models, metrics, explainability, WSL2 verification
- `hiep-hiep186` — Backend/Realtime: API, PostgreSQL, WebSocket, alerts/feedback/audit
- `Hoanglv253` — Linux/MLOps/Graph: Docker/Compose, scripts, ops, monitoring
- Thank you — questions?

Visual: four cards with GitHub avatars; `[TBD: full names of the three members for the slide]`.

Note: ML-01 to ML-05 were implemented by Hảo before the 4-person assignment; `ml/`
is now owned by BauThai04 (see `docs/TASKS.md`). Say this if asked who built what.
