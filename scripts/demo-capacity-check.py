"""Step-load capacity check for the demo stack, executed inside the running API container.

Closed-loop (no pacing) ingest at increasing client counts to find where latency or
errors start to degrade. Uses synthetic transactions and one temporary analyst; removes
only its own unreviewed transactions, revokes sessions and disables the analyst even when
a step fails. Results describe this machine and Docker setup only, not production capacity.
"""
import json
import math
import os
import secrets
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

from app.auth import AuthStore, COOKIE
from app.database import Database


BASE = "http://127.0.0.1:8000"
STEPS = [1, 2, 4, 8, 16, 32]
STEP_SECONDS = 15
P95_LIMIT_MS = 500
ERROR_LIMIT = 0.01
SCENARIOS = [("PAYMENT", "100.00"), ("TRANSFER", "100.00"), ("CASH_OUT", "10000000.00")]


def percentile(values, q):
    return values[math.ceil(len(values) * q) - 1] if values else None


def main():
    db = Database({"host": os.environ["PGHOST"], "dbname": os.environ["PGDATABASE"],
                   "user": os.environ["PGUSER"], "password": os.environ["PGPASSWORD"]})
    run_id = "capacity-" + secrets.token_hex(6)
    password = secrets.token_urlsafe(32)
    report = {"run_id": run_id, "utc": datetime.now(timezone.utc).isoformat(), "status": "failed",
              "scope": f"closed-loop HTTP ingest over container loopback, {STEP_SECONDS}s per step, no pacing; "
                       "auth, LightGBM scoring, policy and PostgreSQL write included; "
                       "not browser/WebSocket latency and not a production capacity commitment",
              "criteria": f"a step passes when error rate <= {ERROR_LIMIT:.0%} and p95 <= {P95_LIMIT_MS} ms",
              "steps": []}
    AuthStore(db).create_user(run_id, password, "analyst")
    try:
        jar = CookieJar()
        login = Request(BASE + "/api/auth/login",
                        data=json.dumps({"username": run_id, "password": password}).encode(),
                        headers={"Content-Type": "application/json", "X-Requested-With": "FraudShield"})
        with build_opener(HTTPCookieProcessor(jar)).open(login, timeout=15) as response:
            assert response.status == 200
            response.read()
        cookie = next(c.value for c in jar if c.name == COOKIE)
        headers = {"Content-Type": "application/json", "X-Requested-With": "FraudShield",
                   "Cookie": f"{COOKIE}={cookie}"}
        with urlopen(Request(BASE + "/api/metrics", headers=headers), timeout=10) as response:
            metrics = json.load(response)
        assert metrics["model_version"] == "paysim-lightgbm-v1"
        report.update(model_sha256=metrics["model_sha256"], policy=metrics.get("decision_policy"),
                      cpu_count=os.cpu_count())

        for clients in STEPS:
            deadline = time.perf_counter() + STEP_SECONDS

            def worker(worker_id, clients=clients, deadline=deadline):
                samples, errors, decisions, count = [], Counter(), Counter(), 0
                while time.perf_counter() < deadline:
                    kind, amount = SCENARIOS[count % 3]
                    payload = {"transaction_id": f"{run_id}-c{clients}-w{worker_id}-{count}", "step": 350,
                               "type": kind, "amount": amount}
                    tick = time.perf_counter()
                    try:
                        request = Request(BASE + "/api/transactions", data=json.dumps(payload).encode(), headers=headers)
                        with urlopen(request, timeout=15) as response:
                            body = json.load(response)
                            assert response.status == 201 and body["transaction"] == payload
                            decisions[body["decision"]] += 1
                        samples.append((time.perf_counter() - tick) * 1000)
                    except HTTPError as error:
                        errors[f"HTTP {error.code}"] += 1
                    except Exception as error:  # timeouts, resets, assertion failures
                        errors[type(error).__name__] += 1
                    count += 1
                return samples, errors, decisions, count

            started = time.perf_counter()
            with ThreadPoolExecutor(max_workers=clients) as pool:
                results = list(pool.map(worker, range(clients)))
            elapsed = time.perf_counter() - started
            values = sorted(v for samples, _, _, _ in results for v in samples)
            errors = sum((r[1] for r in results), Counter())
            decisions = sum((r[2] for r in results), Counter())
            attempts = sum(r[3] for r in results)
            error_rate = sum(errors.values()) / attempts if attempts else 1
            p95 = percentile(values, .95)
            step = {"clients": clients, "seconds": round(elapsed, 2), "attempted": attempts,
                    "created": len(values), "completed_per_second": round(len(values) / elapsed, 2),
                    "p50_ms": round(percentile(values, .5), 2) if values else None,
                    "p95_ms": round(p95, 2) if p95 is not None else None,
                    "max_ms": round(values[-1], 2) if values else None,
                    "error_rate": round(error_rate, 4), "errors": dict(errors), "decisions": dict(decisions),
                    "pass": error_rate <= ERROR_LIMIT and p95 is not None and p95 <= P95_LIMIT_MS}
            report["steps"].append(step)
            print(f"clients={clients:>2}  {step['completed_per_second']:>7}/s  p95={step['p95_ms']} ms  "
                  f"errors={step['error_rate']:.2%}  {'PASS' if step['pass'] else 'DEGRADED'}", flush=True)
            if not step["pass"]:
                break

        passing = [s for s in report["steps"] if s["pass"]]
        best = max(passing, key=lambda s: s["completed_per_second"]) if passing else None
        report["max_sustainable"] = best and {k: best[k] for k in ("clients", "completed_per_second", "p95_ms")}
        report["knee"] = next(({"clients": s["clients"], "p95_ms": s["p95_ms"], "error_rate": s["error_rate"]}
                               for s in report["steps"] if not s["pass"]), None)
        report["status"] = "complete"
    finally:
        with db.connect() as conn:
            conn.execute("DELETE FROM auth_sessions WHERE username = %s", (run_id,))
            conn.execute("UPDATE app_users SET active = false WHERE username = %s", (run_id,))
        with db.connect() as conn:
            deleted = conn.execute("""DELETE FROM transactions t WHERE transaction_id LIKE %s
                AND NOT EXISTS (SELECT 1 FROM analyst_feedback f WHERE f.transaction_id = t.transaction_id)
                AND NOT EXISTS (SELECT 1 FROM audit_logs a WHERE a.transaction_id = t.transaction_id)""",
                                   (run_id + "-%",)).rowcount
        report["cleanup"] = {"analyst_disabled": True, "sessions_revoked": True, "deleted_test_transactions": deleted}
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
