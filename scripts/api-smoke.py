"""Repeatable API check; leaves one labeled demo transaction in PostgreSQL."""
import json
import os
import secrets
from http.cookiejar import CookieJar
from urllib.request import build_opener, HTTPCookieProcessor
from app.auth import AuthStore
from app.database import Database
from urllib.error import HTTPError
from urllib.request import Request

BASE = "http://127.0.0.1:8000"
opener = build_opener(HTTPCookieProcessor(CookieJar()))
db = Database({"host": os.environ["PGHOST"], "dbname": os.environ["PGDATABASE"],
               "user": os.environ["PGUSER"], "password": os.environ["PGPASSWORD"]})
username = "smoke_" + secrets.token_hex(8)
password = secrets.token_urlsafe(32)
AuthStore(db).create_user(username, password, "analyst")
import atexit


@atexit.register
def cleanup_account():
    with db.connect() as conn:
        conn.execute("DELETE FROM auth_sessions WHERE username = %s", (username,))
        conn.execute("DELETE FROM app_users WHERE username = %s", (username,))


def call(path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(BASE + path, data=data, headers={"Content-Type": "application/json", "X-Requested-With": "FraudShield"})
    try:
        with opener.open(request, timeout=15) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        return exc.code, json.load(exc)


assert call("/health/ready")[0] == 200
assert call("/api/transactions")[0] == 401
assert call("/api/auth/login", {"username": username, "password": password})[0] == 200
payload = {"transaction_id": "smoke-baseline-v1", "step": 1, "type": "TRANSFER", "amount": "1000.00"}
status, first = call("/api/transactions", payload)
assert status in (200, 201), first
assert 0 <= first["model_score"] <= 1
assert first["decision"] in (None, "APPROVE", "REVIEW", "BLOCK_SIMULATED")
status, replay = call("/api/transactions", payload)
assert status == 200 and replay == first
assert call("/api/transactions", {**payload, "amount": "1001.00"})[0] == 409
status, saved = call("/api/transactions/" + payload["transaction_id"])
assert status == 200 and saved == first
assert call("/api/transactions", {**payload, "isFraud": 1})[0] == 422
print("PASS: readiness, scoring, replay, conflict, stored result and leakage-field rejection")
print(json.dumps(first, indent=2))
