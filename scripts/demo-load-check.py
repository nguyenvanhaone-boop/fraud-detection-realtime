"""Bounded demo concurrency/WS check, executed inside the running API container.

Uses synthetic transactions and one temporary analyst. Removes only its own
transactions, revokes sessions and disables the analyst even when a check fails.
This short closed-loop smoke check is not a sustained capacity benchmark.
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
from threading import Barrier
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

from websockets.sync.client import connect

from app.auth import AuthStore, COOKIE
from app.database import Database


BASE = "http://127.0.0.1:8000"
WORKERS = 8
COUNT = 80


def summary(samples):
    values = sorted(samples)
    return {"samples": len(values), "p50_ms": values[math.ceil(len(values) * .5) - 1],
            "p95_ms": values[math.ceil(len(values) * .95) - 1], "max_ms": values[-1]}


def main():
    db = Database({"host": os.environ["PGHOST"], "dbname": os.environ["PGDATABASE"],
                   "user": os.environ["PGUSER"], "password": os.environ["PGPASSWORD"]})
    run_id = "loadcheck-" + secrets.token_hex(8)
    password = secrets.token_urlsafe(32)
    scenarios = [("PAYMENT", "100.00"), ("TRANSFER", "100.00"), ("CASH_OUT", "10000000.00")]
    payloads = [{"transaction_id": f"{run_id}-{index:03}", "step": 350,
                 "type": scenarios[index % 3][0], "amount": scenarios[index % 3][1]}
                for index in range(COUNT + 4)]
    ids = [p["transaction_id"] for p in payloads]
    report = {"run_id": run_id, "utc": datetime.now(timezone.utc).isoformat(),
              "status": "failed", "workers": WORKERS,
              "scope": "short closed-loop HTTP over container loopback, through full JSON response; "
                       "auth, scoring and DB included; not browser latency or sustained capacity"}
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

        def call(path, payload=None):
            request = Request(BASE + path, data=None if payload is None else json.dumps(payload).encode(),
                              headers={"Content-Type": "application/json", "X-Requested-With": "FraudShield",
                                       "Cookie": f"{COOKIE}={cookie}"})
            started = time.perf_counter()
            try:
                response = urlopen(request, timeout=15)
            except HTTPError as error:
                response = error
            with response:
                body = json.load(response)
                return response.status, body, (time.perf_counter() - started) * 1000

        def ingest(payload):
            return call("/api/transactions", payload)

        metrics = call("/api/metrics")[1]
        assert metrics["model_version"] == "paysim-lightgbm-v1"
        assert metrics["decision_policy"]["mode"] == "demo"
        report.update(model_sha256=metrics["model_sha256"], policy=metrics["decision_policy"])
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            started = time.perf_counter()
            created = list(pool.map(ingest, payloads[:COUNT]))
            duration = time.perf_counter() - started
            assert all(status == 201 for status, _, _ in created)
            assert all(result["transaction"] == payload
                       for payload, (_, result, _) in zip(payloads, created))
            replayed = list(pool.map(ingest, payloads[:COUNT]))
            assert all(status == 200 and result == saved[1]
                       for saved, (status, result, _) in zip(created, replayed))
            report["ingest"] = {**summary([r[2] for r in created]), "created": COUNT,
                                "batch_seconds": duration, "completed_per_second": COUNT / duration,
                                "decisions": dict(Counter(r[1]["decision"] for r in created))}
            report["replay"] = {**summary([r[2] for r in replayed]), "replayed": COUNT}

            # All workers submit one previously unseen ID at the same time.
            barrier = Barrier(WORKERS, timeout=15)

            def race(_):
                barrier.wait()
                return ingest(payloads[COUNT])

            raced = list(pool.map(race, range(WORKERS)))
            assert Counter(r[0] for r in raced) == {201: 1, 200: WORKERS - 1}
            assert all(r[1] == raced[0][1] for r in raced)
            report["same_id_race"] = {"created": 1, "replayed": WORKERS - 1,
                                      "identical_responses": True}
        conflict = {**payloads[COUNT], "amount": "101.00"}
        assert ingest(conflict)[0] == 409
        assert call("/api/transactions/" + ids[COUNT])[1] == raced[0][1]
        report["conflict_preserves_original"] = True

        delivery = []
        with connect("ws://127.0.0.1:8000/ws/events", additional_headers={"Cookie": f"{COOKIE}={cookie}"},
                     open_timeout=10) as ws:
            json.loads(ws.recv(timeout=10))
            for payload in payloads[COUNT + 1:]:
                started = time.perf_counter()
                status, saved, _ = ingest(payload)
                assert status == 201
                deadline = started + 10
                while True:
                    remaining = deadline - time.perf_counter()
                    assert remaining > 0, "Transaction absent from WS for 10 seconds"
                    frame = json.loads(ws.recv(timeout=remaining))
                    if saved in frame["data"]["transactions"]:
                        delivery.append((time.perf_counter() - started) * 1000)
                        break
        report["websocket"] = {"samples_ms": delivery,
                               "scope": "POST start to matching snapshot on an already open socket; "
                                        "3 samples, not a percentile estimate"}
        with db.connect() as conn:
            count = conn.execute("SELECT count(*) AS n FROM transactions WHERE transaction_id = ANY(%s)",
                                 (ids,)).fetchone()["n"]
        assert count == len(payloads)
        report["persisted_unique"] = count
        report["status"] = "complete"
    finally:
        # Revoke access first; never delete feedback/audit if an analyst reviewed a test row.
        with db.connect() as conn:
            conn.execute("DELETE FROM auth_sessions WHERE username = %s", (run_id,))
            conn.execute("UPDATE app_users SET active = false WHERE username = %s", (run_id,))
        with db.connect() as conn:
            conn.execute("""DELETE FROM transactions t WHERE transaction_id = ANY(%s)
                AND NOT EXISTS (SELECT 1 FROM analyst_feedback f WHERE f.transaction_id = t.transaction_id)
                AND NOT EXISTS (SELECT 1 FROM audit_logs a WHERE a.transaction_id = t.transaction_id)""", (ids,))
            remaining = conn.execute("SELECT count(*) AS n FROM transactions WHERE transaction_id = ANY(%s)",
                                     (ids,)).fetchone()["n"]
        report["cleanup"] = {"analyst_disabled": True, "sessions_revoked": True,
                             "remaining_reviewed_transactions": remaining}
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
