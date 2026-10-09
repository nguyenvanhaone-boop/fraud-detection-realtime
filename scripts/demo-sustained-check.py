"""Two-minute paced load on a disposable database, invoked by release-check.sh."""
import json
import math
import os
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

from app.auth import AuthStore, COOKIE
from app.database import Database
from websockets.sync.client import connect


def main():
    if os.environ.get("FRAUD_ISOLATED_CHECK") != "1":
        raise SystemExit("Run only via release-check.sh against its disposable database")
    db = Database({"host": os.environ["PGHOST"], "dbname": os.environ["PGDATABASE"],
                   "user": os.environ["PGUSER"], "password": os.environ["PGPASSWORD"]})
    username = "sustained-" + secrets.token_hex(6)
    password = secrets.token_urlsafe(32)
    auth = AuthStore(db)
    auth.create_user(username, password, "analyst")
    base = "http://127.0.0.1:8000"
    try:
        jar = CookieJar()
        login = Request(base + "/api/auth/login", data=json.dumps({"username": username, "password": password}).encode(),
                        headers={"Content-Type": "application/json", "X-Requested-With": "FraudShield"})
        with build_opener(HTTPCookieProcessor(jar)).open(login, timeout=15) as response:
            assert response.status == 200
        cookie = next(c.value for c in jar if c.name == COOKIE)
        headers = {"Content-Type": "application/json", "X-Requested-With": "FraudShield", "Cookie": f"{COOKIE}={cookie}"}
        with urlopen(Request(base + "/api/metrics", headers=headers), timeout=10) as response:
            metrics = json.load(response)
        assert metrics["model_version"] == "paysim-lightgbm-v1"
        assert metrics["decision_policy"]["mode"] == "demo"
        started = time.perf_counter()
        deadline = started + 120

        def worker(worker_id):
            samples, errors, count = [], {}, 0
            while time.perf_counter() < deadline:
                payload = {"transaction_id": f"{username}-{worker_id}-{count}", "step": 350,
                           "type": "TRANSFER", "amount": "100.00"}
                tick = time.perf_counter()
                try:
                    with urlopen(Request(base + "/api/transactions", data=json.dumps(payload).encode(), headers=headers), timeout=10) as response:
                        result = json.load(response)
                        assert response.status == 201 and result["transaction"] == payload
                        assert result["decision"] == "REVIEW"
                    samples.append((time.perf_counter() - tick) * 1000)
                except Exception as error:
                    key = type(error).__name__
                    errors[key] = errors.get(key, 0) + 1
                count += 1
                time.sleep(max(0, min(.2 - (time.perf_counter() - tick), deadline - time.perf_counter())))
            return samples, errors, count

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(worker, range(8)))
        elapsed = time.perf_counter() - started
        values = sorted(value for samples, _, _ in results for value in samples)
        errors = sum(sum(err.values()) for _, err, _ in results)
        attempts = sum(count for _, _, count in results)
        with db.connect() as conn:
            persisted = conn.execute("SELECT count(*) AS n FROM transactions WHERE transaction_id LIKE %s", (username + "-%",)).fetchone()["n"]
        with connect("ws://127.0.0.1:8000/ws/events", additional_headers={"Cookie": f"{COOKIE}={cookie}"}, open_timeout=10) as ws:
            snapshot = json.loads(ws.recv(timeout=10))
        assert any(row["transaction"]["transaction_id"].startswith(username) for row in snapshot["data"]["transactions"])
        p95 = values[math.ceil(len(values) * .95) - 1] if values else None
        passed = errors == 0 and persisted == len(values) and p95 is not None and p95 < 500
        print(json.dumps({"status": "complete" if passed else "failed", "run_id": username,
                          "scope": "120 seconds, 8 closed-loop clients paced to at most 5 requests/s each; container loopback; not maximum capacity or soak test",
                          "model_sha256": metrics["model_sha256"], "seconds": elapsed,
                          "attempted": attempts, "created": len(values), "persisted": persisted,
                          "errors": errors, "error_rate": errors / attempts if attempts else 1,
                          "completed_per_second": len(values) / elapsed, "p95_ms": p95,
                          "max_ms": max(values) if values else None, "websocket_snapshot": "pass",
                          "criteria": "zero errors, matching persisted count, successful-request p95 < 500 ms (demo target)"}, indent=2))
        assert passed, "Sustained demo criteria failed"
    finally:
        with db.connect() as conn:
            conn.execute("DELETE FROM auth_sessions WHERE username = %s", (username,))
            conn.execute("UPDATE app_users SET active = false WHERE username = %s", (username,))


if __name__ == "__main__":
    main()
