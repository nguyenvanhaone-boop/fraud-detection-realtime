# Transaction scoring API

FastAPI accepts a demo transaction, scores it with Logistic Regression by
default or optional LightGBM and stores the request/result in PostgreSQL 16. The
dashboard reads these transactions via REST and WebSocket snapshots. Opt-in
demo policy creates persisted simulated alerts (DEC-021); Redis is deferred.
Manual analyst feedback and audit history are persisted separately from scores.

## Run with Docker

From the repository root, with Docker Engine/Desktop and Compose v2 running:

```bash
bash scripts/api-service.sh init
bash scripts/api-service.sh up
bash scripts/api-service.sh smoke
bash scripts/api-service.sh ps
```

`init` creates a random PostgreSQL password in ignored `infra/.env.api` with
mode 600 and preserves an existing file. Keep this file with the database
volume: changing its password does not rotate an initialized database's password.
Edit `API_PORT` in that file to change the host port (default 8000).

Open http://127.0.0.1:8000/docs for Swagger UI. The API binds to host loopback;
PostgreSQL is only exposed inside the Compose network. API runs as UID 10001.
Use an SSH tunnel when running on Ubuntu. Data APIs require a login session.
Create individual accounts with the interactive command (password is not echoed):

```bash
bash scripts/api-service.sh create-user your_analyst analyst
bash scripts/api-service.sh create-user your_viewer viewer
```

Open the dashboard and sign in. No default credentials are shipped.
Passwords must contain 12-256 characters. Username: 1-80 ASCII letters,
digits, underscores or hyphens. Existing users are never overwritten.

```bash
bash scripts/api-service.sh restart
# Wait for healthy in ps, then:
bash scripts/api-service.sh smoke
bash scripts/api-service.sh logs
bash scripts/api-service.sh down
```

`down` preserves the named database volume. Smoke creates/replays one labeled
demo transaction, `smoke-baseline-v1`, using a temporary random analyst
account that is removed when the smoke process exits normally. Migrations run on startup under an
advisory lock and verify the applied SQL checksum. Do not edit an applied
migration; add a new numbered SQL file for subsequent schema changes. Startup
applies pending files in order within a transaction and checks old checksums.

## Contract (baseline demo, pending team review)

`POST /api/transactions` takes only:

```json
{"transaction_id":"demo-1","step":1,"type":"TRANSFER","amount":"1000.00"}
```

- ID: 1-64 ASCII letters, digits, underscores or hyphens.
- Step: integer from 1 through 2147483647.
- Type: `CASH_IN`, `CASH_OUT`, `DEBIT`, `PAYMENT` or `TRANSFER`.
- Amount: nonnegative decimal, at most 16 digits and 2 decimal places;
  canonical storage uses a decimal string with two places.
- Unknown fields, including labels/balances, return 422 before persistence.

New IDs return 201. Replaying the same canonical payload returns 200 with
the original score and timestamp, without rescoring. A different payload
for an existing ID returns 409, including competing concurrent submissions.

Responses contain `transaction`, `model_score` (0-1), `risk_score` (display-only
0-100), `reason_codes` (positive contributions from the active model), `model_version`,
`model_sha256`, `received_at`, `scoring_mode` (`baseline_demo` or `lightgbm_runtime`),
`score_semantics: "uncalibrated_ranking_score"` and `decision` (null by default).
The score is not a calibrated fraud probability or an operational decision.
Reason codes describe ranking contributions and are not causal explanations.

The runtime defaults to `SCORING_MODEL=baseline`. Setting
`SCORING_MODEL=lightgbm` requires the locally supplied `lightgbm_v1.json` and
`lightgbm_v1.txt` artifacts plus the optional LightGBM package in the image;
startup fails closed when either contract is missing. The LightGBM path returns
TreeSHAP reason codes, `explanation_method`, `explanation` and `artifact_sha256`.
With `DECISION_POLICY=disabled` (default), `decision` remains null. Explicit
`demo` policy requires `DEMO_REVIEW_THRESHOLD` and accepts an optional higher
`DEMO_BLOCK_THRESHOLD`; results become APPROVE, REVIEW or BLOCK_SIMULATED.
Stored `decision_policy` records the mode, version, thresholds and simulated flag.
Decisions compare unrounded scores, and replay preserves the original policy and
decision. Historical rows without policy return null. No real funds are blocked.
Use `scripts/demo-service.sh` and [the demo runbook](../docs/DEMO_RUNBOOK.md)
for the illustrative LightGBM configuration; thresholds are not calibrated banking policy.

The LightGBM Compose override mounts `ml/artifacts` read-only and selects the
`runtime-lightgbm` image target. Neither model files nor datasets enter the image.
Place the matching `lightgbm_v1.json` and `lightgbm_v1.txt` in `ml/artifacts/`
on the deployment host, readable by container UID 10001, then run:

```bash
docker compose --env-file infra/.env.api \
  -f infra/compose.api.yaml -f infra/compose.lightgbm.yaml up --build -d --wait
curl --fail http://127.0.0.1:8000/health/ready
```

Readiness must report `paysim-lightgbm-v1`. Use `sudo` on Ubuntu if the operator
does not have Docker access. To roll back, keep `SCORING_MODEL=baseline` and
`API_BUILD_TARGET=runtime` (the defaults), and run `bash scripts/api-service.sh up`.
Both modes use the same database volume. Existing IDs retain their original
model score, reasons and timestamps through either switch; new IDs use the active
model. Historical records without explanations return an empty reason list and
`explanation_method: null`, and are not rescored or backfilled. The dashboard
handles older API responses and does not average scores from different models.

`GET /api/transactions` returns a newest-first array with `limit` (1-100,
default 50) and `offset` (0-10000, default 0). `GET /api/transactions/{id}`
returns the stored result or 404. `/health/live` checks the process;
`/health/ready` checks the initialized model/database. Database errors return
503 without exposing connection details. Model/contract hash mismatch fails startup.

`GET /api/dashboard` returns `{total, transactions}` using a repeatable-read
snapshot and at most 100 newest records. `/ws/events` sends the same snapshot
every two seconds; it is intentionally a simple realtime bridge until the
Redis/worker path is added. Localhost browser origins are allowed by default;
set `WEB_ORIGINS` when the dashboard runs on another origin. The dashboard
uses both endpoints automatically and reconnects with backoff.
The WebSocket is server-push only: unexpected text or binary client frames are
closed with code 1003, while a database outage closes with 1013 so the client
can reconnect and resync.

`GET /metrics` (DEC-024) serves Prometheus text format without login: aggregate
request/ingest histograms, scored/replayed counters by simulated decision, model
info and process CPU/RAM. Labels are route templates, never transaction IDs.

`GET /api/metrics` returns the loaded artifact's validation/test evaluation,
model SHA-256, offline threshold, current decision policy and server `latency`.
Latency uses the last 1000 successful HTTP 201 ingests per API process since
restart (auth/scoring/persistence); it excludes transport, WebSocket, errors and
replays. Empty windows return null p95. Model evaluation remains offline and
does not measure quality of the live demo stream.

`GET /api/review-candidates?limit=100` ranks stored transactions by model score,
then received_at and ID, and only includes the current artifact's SHA-256.
The limit is 1-100. It returns `operational_threshold: null`; no offline
threshold is applied by this ranking endpoint.

`GET /api/alerts` returns `{items, policy}` for persisted REVIEW and
BLOCK_SIMULATED transactions across models, newest first, with `limit` (1-100,
default 100) and `offset` (0-10000). `GET /api/alerts/{id}` returns a stored alert
or 404. Each transaction ID is its alert ID; feedback uses the existing transaction
feedback endpoint. `/alerts` polls the alert list every five seconds. Disabling
policy does not remove historical alerts. Migration 004 adds the partial index.

Dashboard local defaults to the current hostname on port 8000. Set
`PUBLIC_API_URL` on the web process/Compose to a browser-reachable API URL
if using a different port or host; add the exact web origin to `WEB_ORIGINS`
on the API. For an Ubuntu SSH tunnel, forward both web and API ports.

## Authentication and authorization

POST `/api/auth/login` accepts `{username, password}` and returns `{username, role}`
with an HttpOnly, SameSite=Strict cookie. GET `/api/auth/me` returns the current
user; POST `/api/auth/logout` revokes the current session and clears the cookie.
Sessions last 8 hours, survive API restarts, and are stored as token hashes.
All `/api/` data routes and `/ws/events` require an active session. Viewer
can read; analyst can additionally ingest transactions and save feedback.
Role changes/disabled accounts take effect on the next request or WS snapshot.
Unauthenticated requests return 401, insufficient roles return 403.

Every write, including login/logout, requires `X-Requested-With: FraudShield`.
If Origin is present it must match WEB_ORIGINS. Browser fetch calls must use
`credentials: "include"`; WebSocket sends the cookie automatically. Use the
same hostname for web/API (do not mix localhost with 127.0.0.1). Cross-site
deployments are not supported by the Strict cookie. Set COOKIE_SECURE=true
with HTTPS; false is only for local HTTP. The default ports remain loopback.

Login is limited to 10 attempts per username and 50 per client IP per 15-minute
window, including successful attempts; 429 means retry after the window.
Limits survive restart. X-Forwarded-For is not trusted: a reverse proxy will
share one IP bucket until a trusted proxy design is added. Validation responses
never echo login credentials. API responses use Cache-Control: no-store.
Malformed or damaged stored password hashes fail closed as the same generic 401
login error; they do not create a session or expose a hashing exception.
Health/OpenAPI/docs remain public; interactive Swagger writes also need the
custom header. Use the dashboard or an authenticated API client for writes.
No MFA, password recovery, self-registration or user management UI is included.

## Analyst feedback (authenticated identity)

`GET /api/transactions/{id}/feedback` returns version 0 / NEW when a stored
transaction has not been reviewed; a missing transaction returns 404.
`PUT` to the same path takes the complete editable state:

```json
{"request_id":"4f24f965-6510-4a89-801c-4313f155c070","expected_version":0,"assigned_to":"your_analyst","status":"INVESTIGATING","conclusion":null,"note":"Checking demo data"}
```

Statuses are NEW, INVESTIGATING, RESOLVED. Investigation/resolution requires
an assignee; resolution also requires a FRAUD/LEGITIMATE conclusion and note.
Other statuses require a null conclusion. Assignee must be an active analyst
username, limited to 80 characters; notes to 4000. All fields are required (assignee
and conclusion may be null under these rules); extra fields return 422.

Updates increment version. A stale expected_version returns 409. Retrying
the same request_id with the same payload returns its original result,
without another audit entry; changing a reused request payload returns 409.
For a new edit use a new UUID and the latest version. The UI freezes an
uncertain request for retry and preserves drafts when a conflict occurs.
Replay is checked before validating the current assignee, so a completed
request remains idempotent if that analyst is later disabled or changes role.
New edits still require an active analyst assignee.
An old replay can return an older version: GET reads the latest state.

`GET /api/audit?transaction_id=demo-1&limit=20&before_id=123` returns newest
first, with string IDs, actor, timestamp and complete before/after state.
transaction_id/before_id are optional; limit defaults to 50 (1–100).
The feedback update and audit insert commit together or both roll back.
There are no audit update/delete endpoints. DB administrators can still
alter data: this is not a tamper-proof audit system. Actor is derived from
the session; supplying an actor field returns 422. New audit entries have
actor_verified=true; older self-reported history remains false. Replay checks
include actor identity, so another analyst cannot reuse a prior request UUID.

The model score/decision is unchanged by analyst feedback. Simulated alerts
require the explicit demo policy. `/audit` and each transaction's detail page
show persisted history and poll it every five seconds.

## Integration tests

```bash
bash scripts/api-test.sh
```

The script builds the test image, creates a separate Compose project with a
temporary PostgreSQL database in tmpfs, propagates pytest's exit code and
cleans up its containers/network. It does not use `infra/.env.api` or the
demo database volume. Tests cover score parity, restart/replay, concurrent
idempotency/conflict, validation, pagination, database failure and checksums.
GitHub Actions runs these tests and the demo smoke on Ubuntu 24.04. The suite
also covers migration upgrade, validation, concurrent feedback, idempotent
retry, stale-version conflicts, atomic rollback and audit pagination; session
expiry/revocation/restart, viewer denial, actor spoofing, CSRF/CORS, login limits,
password/token hashing and cookie settings. The suite also trains a small synthetic
LightGBM fixture to check persistence, model switching, rollback, metrics, snapshots,
and startup rejection of missing or damaged artifacts without local PaySim files.

`backend/requirements.in` lists direct runtime dependencies;
`requirements.txt` pins the resolved runtime set, and
`requirements-test.txt` adds test dependencies. Docker uses Python 3.12.
Final deployment evidence must still be collected on the team's Ubuntu VM.
