# Ubuntu demo concurrency and realtime evidence

Run: `loadcheck-b23349057a07fd5f`, 2026-10-07 08:53:11 UTC.
Command: `bash scripts/demo-service.sh load-check` inside the Ubuntu checkout,
executed with Docker privileges. Raw result: [JSON](2026-10-07-load-check.json).

## Environment and method

- Ubuntu 24.04 ARM64 VM, 2 vCPUs, 3899 MiB RAM; Docker API/PostgreSQL.
- Model `paysim-lightgbm-v1`, SHA-256
  `E0B19BF1B8E47E9807E9BF4BA670EF9C725B150EDF9CE6F759FDDD29F04AEEE9`.
- Demo policy review 0.0011758743211919232, block 0.5. Synthetic PAYMENT,
  TRANSFER and CASH_OUT inputs; no model quality conclusions from this run.
- Eight concurrent clients, 80 requests, short closed-loop batch using one
  temporary analyst. Timings include HTTP through full JSON response decoding
  over container loopback, authentication, scoring and database persistence.
- No warmup phase or latency SLO was imposed. Functional assertions determine
  pass/fail; timings describe this run only.

## Results

| Check | Result |
|---|---|
| New transactions | 80/80 HTTP 201 |
| Decisions | 27 APPROVE, 27 REVIEW, 26 BLOCK_SIMULATED |
| HTTP ingest p50 / p95 / max | 86.61 / 115.23 / 141.67 ms |
| Ingest batch duration | 0.8884 seconds |
| Observed batch completion rate | 90.05 requests/second |
| Replay | 80/80 HTTP 200, exact original JSON preserved |
| HTTP replay p50 / p95 / max | 47.35 / 63.83 / 68.50 ms |
| Eight simultaneous requests for one new ID | One 201, seven 200; identical responses |
| Same ID, changed payload | HTTP 409; original unchanged |
| Unique records persisted | 84 (80 batch, one race, three WS probes) |
| Already-open WS, POST start to matching snapshot | 2046.76 / 2037.53 / 2039.92 ms |
| Cleanup | All 84 test transactions removed; analyst disabled, sessions revoked |

The WS timings include the two-second snapshot interval. They are different
from the earlier 14.98 ms reconnect-to-first-snapshot measurement. Three samples
do not establish WS p95. The server's rolling p95 window contains earlier traffic
and test traffic; it is not an isolated statistic for this batch.

## Limits and remaining checks

This short loopback run is concurrency smoke evidence, not a sustained capacity
estimate, stress/soak test, network benchmark, or browser end-to-end test. The
measured completion rate must not be used as a production throughput guarantee.
The browser tool reported `Codex auth token is unavailable`, so current UI
interaction could not be verified during the load run. A later browser session
on the same date verified ingest, alert detail, analyst v1/v2 feedback and audit
under hao2; see the latest HANDOFF and `2026-10-07-ui-audit.jpg`. VM reboot, clean-machine
deployment and contract/schema team review remain outstanding.

The harness reports status `failed` and returns nonzero on assertion/request
failure, attempts cleanup in `finally`, and preserves reviewed test rows with
their audit history. Forced process termination can prevent cleanup. No real
customer data, production traffic or real blocking is involved.
