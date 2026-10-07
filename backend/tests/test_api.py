import hashlib
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import psycopg
import pytest
from fastapi.testclient import TestClient

from app.auth import AuthStore
from app.database import Database
from app.main import ROOT, create_app
from fraud_ml.baseline import PortableLogisticScorer
from fraud_ml.preprocessing import StreamingPreprocessor


@pytest.fixture
def database():
    # Destructive cleanup is confined to the dedicated ephemeral test DB.
    assert os.environ.get("PGDATABASE") == "fraud_test"
    db = Database({
        "host": os.environ["PGHOST"], "dbname": "fraud_test",
        "user": os.environ["PGUSER"], "password": os.environ["PGPASSWORD"],
    })
    db.migrate()
    with db.connect() as conn:
        conn.execute("TRUNCATE audit_logs, analyst_feedback, transactions, auth_sessions, app_users, login_attempts")
    AuthStore(db).create_user("analyst", "test-password-123", "analyst")
    AuthStore(db).create_user("viewer", "viewer-password-123", "viewer")
    return db


class LoggedInClient(TestClient):
    def __enter__(self):
        super().__enter__()
        self.headers["X-Requested-With"] = "FraudShield"
        assert self.post("/api/auth/login", json={"username": "analyst", "password": "test-password-123"}).status_code == 200
        return self


@pytest.fixture
def client(database):
    with LoggedInClient(create_app(database)) as instance:
        yield instance


PAYLOAD = {"transaction_id": "test-1", "step": 1, "type": "TRANSFER", "amount": "1000.00"}


def test_score_parity_and_replay_after_app_restart(database):
    with LoggedInClient(create_app(database)) as client:
        result = client.post("/api/transactions", json=PAYLOAD)
        assert result.status_code == 201
        saved = result.json()
        processor = StreamingPreprocessor.load_json(ROOT / "ml/config/preprocessor_v1.json")
        scorer = PortableLogisticScorer.load_artifact_json(ROOT / "ml/config/logistic_baseline_v1.json")
        expected = scorer.predict_score(processor.transform(pd.DataFrame([{**PAYLOAD, "amount": 1000}])))[0]
        assert saved["model_score"] == pytest.approx(expected, abs=1e-12)
        assert saved["model_sha256"] == hashlib.sha256((ROOT / "ml/config/logistic_baseline_v1.json").read_bytes()).hexdigest()
        assert saved["decision"] is None
        assert saved["score_semantics"] == "uncalibrated_ranking_score"
        assert saved["risk_score"] == pytest.approx(saved["model_score"] * 100, abs=0.01)
        assert all(item["contribution"] > 0 for item in saved["reason_codes"])
    with LoggedInClient(create_app(database)) as restarted:
        # A stored replay must not invoke scoring again.
        restarted.app.state.scoring.score = lambda _: pytest.fail("replay rescored")
        replay = restarted.post("/api/transactions", json={**PAYLOAD, "amount": 1000})
        assert replay.status_code == 200 and replay.json() == saved
        assert restarted.get("/api/transactions/test-1").json() == saved


def test_conflict_and_pagination(client):
    assert client.post("/api/transactions", json=PAYLOAD).status_code == 201
    assert client.post("/api/transactions", json={**PAYLOAD, "amount": "1001"}).status_code == 409
    assert len(client.get("/api/transactions").json()) == 1
    assert client.get("/api/transactions?offset=1").json() == []
    assert client.get("/api/transactions?limit=101").status_code == 422
    assert client.get("/api/transactions/not-found").status_code == 404


@pytest.mark.parametrize("changes", [
    {"step": 0}, {"step": True}, {"step": 1.5}, {"step": 2147483648},
    {"amount": "NaN"}, {"amount": "Infinity"}, {"amount": -1}, {"amount": True},
    {"amount": "1.001"}, {"amount": "100000000000000"},
    {"type": "INVALID"}, {"transaction_id": ""}, {"transaction_id": "x" * 65},
    {"isFraud": 1}, {"isFlaggedFraud": 1}, {"newbalanceOrig": 0},
])
def test_invalid_input_is_not_persisted(client, changes):
    response = client.post("/api/transactions", json={**PAYLOAD, **changes})
    assert response.status_code == 422, response.text
    assert client.get("/api/transactions").json() == []


def test_concurrent_idempotency(client, database):
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: client.post("/api/transactions", json=PAYLOAD), range(16)))
    assert sorted(r.status_code for r in results) == [200] * 15 + [201]
    assert all(r.json() == results[0].json() for r in results)
    with database.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM transactions").fetchone()["n"] == 1


def test_concurrent_conflicting_payloads(client):
    def send(amount):
        return client.post("/api/transactions", json={**PAYLOAD, "amount": str(amount)})
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(send, range(8)))
    assert sorted(r.status_code for r in results) == [201] + [409] * 7


def test_health_and_database_failure(client, monkeypatch):
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 200
    def unavailable():
        raise psycopg.OperationalError("private database detail")
    monkeypatch.setattr(client.app.state.db, "connect", unavailable)
    assert client.get("/health/live").status_code == 200
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert "private" not in response.text
    assert client.post("/api/transactions", json=PAYLOAD).status_code == 503


def test_tampered_model_contract_fails_startup(database, tmp_path):
    config = tmp_path / "config"
    shutil.copytree(ROOT / "ml/config", config)
    with (config / "preprocessor_v1.json").open("a") as output:
        output.write("\n")
    with pytest.raises(ValueError, match="sha256"):
        with LoggedInClient(create_app(database, config_dir=config)):
            pass


def test_migration_checksum(database):
    with database.connect() as conn:
        conn.execute("UPDATE schema_migrations SET checksum = 'invalid' WHERE version = 1")
    try:
        with pytest.raises(RuntimeError, match="checksum"):
            database.migrate()
    finally:
        migration = ROOT / "backend/migrations/001_transactions.sql"
        checksum = hashlib.sha256(migration.read_text().encode()).hexdigest()
        with database.connect() as conn:
            conn.execute("UPDATE schema_migrations SET checksum = %s WHERE version = 1", (checksum,))


def test_dashboard_snapshot_and_websocket_reconnect(client):
    assert client.get("/api/dashboard").json() == {"total": 0, "transactions": []}
    with client.websocket_connect("/ws/events") as socket:
        assert socket.receive_json() == {"type": "transactions.snapshot", "data": {"total": 0, "transactions": []}}
        saved = client.post("/api/transactions", json=PAYLOAD).json()
        message = socket.receive_json()
        assert message["data"] == {"total": 1, "transactions": [saved]}
    assert client.post("/api/transactions", json=PAYLOAD).status_code == 200
    with client.websocket_connect("/ws/events") as reconnected:
        assert reconnected.receive_json()["data"] == {"total": 1, "transactions": [saved]}


def test_websocket_origin_and_cors(client):
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(WebSocketDisconnect) as denied:
        with client.websocket_connect("/ws/events", headers={"origin": "https://untrusted.example"}):
            pass
    assert denied.value.code == 1008
    with client.websocket_connect("/ws/events", headers={"origin": "http://localhost:3000"}) as socket:
        assert socket.receive_json()["type"] == "transactions.snapshot"
    allowed = client.get("/api/dashboard", headers={"origin": "http://localhost:3000"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    denied = client.get("/api/dashboard", headers={"origin": "https://untrusted.example"})
    assert "access-control-allow-origin" not in denied.headers


@pytest.mark.parametrize("binary", [False, True], ids=["text", "binary"])
def test_websocket_rejects_client_data_frames(client, binary):
    from starlette.websockets import WebSocketDisconnect
    with client.websocket_connect("/ws/events") as socket:
        assert socket.receive_json()["type"] == "transactions.snapshot"
        if binary:
            socket.send_bytes(b"unsupported")
        else:
            socket.send_text("unsupported")
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1003
    with client.websocket_connect("/ws/events") as reconnected:
        assert reconnected.receive_json()["data"] == {"total": 0, "transactions": []}


@pytest.mark.parametrize("failure_site", ["auth", "snapshot"])
def test_websocket_database_failure_and_recovery(client, monkeypatch, failure_site):
    from starlette.websockets import WebSocketDisconnect
    saved = client.post("/api/transactions", json=PAYLOAD).json()

    def unavailable(*args):
        raise psycopg.OperationalError("private database detail")

    with client.websocket_connect("/ws/events") as socket:
        assert socket.receive_json()["data"] == {"total": 1, "transactions": [saved]}
        with monkeypatch.context() as patch:
            if failure_site == "auth":
                patch.setattr(client.app.state.auth, "user", unavailable)
            else:
                patch.setattr(client.app.state.db, "dashboard", unavailable)
            with pytest.raises(WebSocketDisconnect) as closed:
                socket.receive_json()
            assert closed.value.code == 1013
            assert closed.value.reason == "Database unavailable"
    with client.websocket_connect("/ws/events") as reconnected:
        assert reconnected.receive_json()["data"] == {"total": 1, "transactions": [saved]}


def test_dashboard_window_is_bounded(client, database):
    for index in range(105):
        database.save({**PAYLOAD, "transaction_id": f"window-{index}"}, {"model_score": 0.1})
    result = client.get("/api/dashboard").json()
    assert result["total"] == 105 and len(result["transactions"]) == 100
    assert result["transactions"][0]["transaction"]["transaction_id"] == "window-104"


def test_metrics_and_review_candidates(client, database):
    metrics = client.get("/api/metrics")
    assert metrics.status_code == 200
    body = metrics.json()
    assert body["model_version"] == "paysim-logistic-baseline-v1"
    assert body["test"]["pr_auc"] == pytest.approx(0.11049042402150218)
    assert body["latency"]["p95_ms"] is None
    for tx_id, score, model_hash in [
        ("low-score", 0.2, body["model_sha256"]),
        ("high-score", 0.7, body["model_sha256"]),
        ("old-model", 0.99, "old-model-hash"),
    ]:
        database.save({**PAYLOAD, "transaction_id": tx_id}, {
            "model_score": score, "model_version": body["model_version"],
            "model_sha256": model_hash, "decision": None,
        })
    candidates = client.get("/api/review-candidates").json()
    assert candidates["mode"] == "baseline_review_candidates"
    assert candidates["operational_threshold"] is None
    assert [row["transaction"]["transaction_id"] for row in candidates["items"]] == ["high-score", "low-score"]
    assert len(client.get("/api/review-candidates?limit=1").json()["items"]) == 1
    assert client.get("/api/review-candidates?limit=101").status_code == 422


def review_payload(**changes):
    from uuid import uuid4
    return {"request_id": str(uuid4()), "expected_version": 0, "assigned_to": "analyst", "status": "INVESTIGATING", "conclusion": None,
            "note": "Checking demo data", **changes}


def test_feedback_replay_restart_and_history(database):
    path = "/api/transactions/test-1/feedback"
    with LoggedInClient(create_app(database)) as client:
        assert client.get(path).status_code == 404
        client.post("/api/transactions", json=PAYLOAD)
        assert client.get(path).json()["version"] == 0
        request = review_payload()
        first = client.put(path, json=request)
        assert first.status_code == 200
        assert first.json()["version"] == 1
        assert client.put(path, json=request).json() == first.json()
        assert client.put(path, json={**request, "note": "changed"}).status_code == 409
        assert client.put(path, json=review_payload()).status_code == 409
        second = client.put(path, json=review_payload(expected_version=1, status="RESOLVED", conclusion="LEGITIMATE", note="Demo verified"))
        assert second.status_code == 200 and second.json()["version"] == 2
        # Retrying an old successful request does not revert later feedback.
        assert client.put(path, json=request).json() == first.json()
        assert client.get(path).json() == second.json()
        log = client.get("/api/audit?transaction_id=test-1").json()
        assert len(log) == 2
        assert log[0]["before_state"] == first.json()
        assert log[0]["after_state"] == second.json()
        assert log[0]["actor"] == "analyst"
        assert log[0]["actor_verified"] is True
        assert client.get(f'/api/audit?before_id={log[0]["id"]}').json() == [log[1]]
        assert client.get("/api/transactions/test-1").json()["decision"] is None
    with LoggedInClient(create_app(database)) as restarted:
        assert restarted.get(path).json() == second.json()
        assert len(restarted.get("/api/audit").json()) == 2


@pytest.mark.parametrize("changes", [
    {"actor": " "}, {"actor": "x" * 81}, {"expected_version": True}, {"expected_version": -1},
    {"status": "INVALID"}, {"status": "RESOLVED"}, {"assigned_to": None},
    {"status": "RESOLVED", "conclusion": "FRAUD", "note": " "},
    {"conclusion": "FRAUD"}, {"note": "x" * 4001}, {"request_id": "bad"}, {"extra": 1},
])
def test_feedback_validation(client, changes):
    client.post("/api/transactions", json=PAYLOAD)
    assert client.put("/api/transactions/test-1/feedback", json=review_payload(**changes)).status_code == 422
    assert client.get("/api/audit").json() == []


def test_feedback_concurrency_and_atomic_rollback(client, database, monkeypatch):
    client.post("/api/transactions", json=PAYLOAD)
    path = "/api/transactions/test-1/feedback"
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: client.put(path, json=review_payload()), range(8)))
    assert sorted(result.status_code for result in results) == [200] + [409] * 7
    before = client.get(path).json()
    def fail_audit(*args):
        raise psycopg.OperationalError("simulated audit failure")
    monkeypatch.setattr(database, "insert_audit", fail_audit)
    assert client.put(path, json=review_payload(expected_version=1)).status_code == 503
    assert client.get(path).json() == before
    assert len(client.get("/api/audit").json()) == 1


def test_feedback_missing_and_cors(client):
    assert client.put("/api/transactions/missing/feedback", json=review_payload()).status_code == 404
    response = client.options("/api/transactions/test-1/feedback", headers={
        "Origin": "http://localhost:3000", "Access-Control-Request-Method": "PUT",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == 200
    assert "PUT" in response.headers["access-control-allow-methods"]


def test_feedback_concurrent_retries(client):
    client.post("/api/transactions", json=PAYLOAD)
    request = review_payload()
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: client.put("/api/transactions/test-1/feedback", json=request), range(8)))
    assert all(result.status_code == 200 and result.json() == results[0].json() for result in results)
    assert len(client.get("/api/audit").json()) == 1


def test_feedback_replay_survives_assignee_deactivation(client, database):
    AuthStore(database).create_user("backup-analyst", "backup-password-123", "analyst")
    client.post("/api/transactions", json=PAYLOAD)
    path = "/api/transactions/test-1/feedback"
    request = review_payload(assigned_to="backup-analyst")
    first = client.put(path, json=request)
    assert first.status_code == 200

    with database.connect() as conn:
        conn.execute("UPDATE app_users SET active = false WHERE username = 'backup-analyst'")

    # A completed idempotent request must remain replayable even if its assignee changes later.
    assert client.put(path, json=request).status_code == 200
    assert client.put(path, json=review_payload(expected_version=1, assigned_to="backup-analyst")).status_code == 422
    assert len(client.get("/api/audit").json()) == 1


def test_upgrade_from_transactions_only(database):
    saved, _ = database.save(PAYLOAD, {"model_score": 0.2})
    # Simulate the previously deployed schema only in the dedicated test database.
    with database.connect() as conn:
        conn.execute("DROP TABLE audit_logs, analyst_feedback, auth_sessions, app_users, login_attempts")
        conn.execute("DROP INDEX transactions_alert_received_idx")
        conn.execute("DELETE FROM schema_migrations WHERE version >= 2")
    try:
        database.migrate()
        assert database.response(database.get("test-1")) == saved
        assert database.feedback("test-1")["version"] == 0
        database.migrate()
        with database.connect() as conn:
            assert conn.execute("SELECT count(*) AS n FROM schema_migrations").fetchone()["n"] == 4
    finally:
        database.migrate()


def test_anonymous_routes_and_websocket(database):
    from starlette.websockets import WebSocketDisconnect
    with TestClient(create_app(database)) as guest:
        assert guest.get("/health/live").status_code == 200
        for path in ["/api/dashboard", "/api/metrics", "/api/review-candidates", "/api/audit", "/api/transactions", "/api/auth/me"]:
            result = guest.get(path, headers={"Origin": "http://localhost:3000"})
            assert result.status_code == 401
            assert result.headers["cache-control"] == "no-store"
            assert result.headers["access-control-allow-credentials"] == "true"
        assert guest.post("/api/transactions", json=PAYLOAD, headers={"X-Requested-With": "FraudShield"}).status_code == 401
        with pytest.raises(WebSocketDisconnect) as denied:
            with guest.websocket_connect("/ws/events") as socket:
                socket.receive_json()
        assert denied.value.code == 1008


def test_viewer_reads_but_cannot_write(client):
    client.post("/api/transactions", json=PAYLOAD)
    assert client.post("/api/auth/login", json={"username": "viewer", "password": "viewer-password-123"}).status_code == 200
    for path in ["/api/dashboard", "/api/metrics", "/api/review-candidates", "/api/audit", "/api/transactions/test-1/feedback"]:
        assert client.get(path).status_code == 200
    assert client.post("/api/transactions", json={**PAYLOAD, "transaction_id": "forbidden"}).status_code == 403
    assert client.put("/api/transactions/test-1/feedback", json=review_payload()).status_code == 403
    with client.websocket_connect("/ws/events") as socket:
        assert socket.receive_json()["data"]["total"] == 1
    assert client.get("/api/audit").json() == []
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_login_errors_do_not_expose_credentials(database):
    with TestClient(create_app(database), headers={"X-Requested-With": "FraudShield"}) as guest:
        responses = [guest.post("/api/auth/login", json={"username": username, "password": "wrong-password"}) for username in ["analyst", "missing"]]
        assert all(r.status_code == 401 for r in responses)
        assert responses[0].json() == responses[1].json() == {"detail": "Invalid username or password"}
        secret = "do-not-echo-this-password" * 20
        result = guest.post("/api/auth/login", json={"username": "analyst", "password": secret})
        assert result.status_code == 422
        assert "do-not-echo" not in result.text


@pytest.mark.parametrize("encoded", [
    "not-a-valid-scrypt-hash",
    "bcrypt$" + "00" * 16 + "$" + "00" * 64,
    "scrypt$zz$" + "00" * 64,
    "scrypt$$" + "00" * 64,
    "scrypt$" + "00" * 16 + "$",
    "scrypt$" + "00" * 16 + "$" + "00" * 63,
    "scrypt$" + "00" * 16 + "$" + "\u00e9" * 128,
])
def test_malformed_password_hash_fails_as_invalid_login(database, encoded):
    with database.connect() as conn:
        conn.execute("UPDATE app_users SET password_hash = %s WHERE username = 'analyst'", (encoded,))
    with TestClient(create_app(database), headers={"X-Requested-With": "FraudShield"}) as guest:
        response = guest.post("/api/auth/login", json={"username": "analyst", "password": "test-password-123"})
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid username or password"}
        assert "set-cookie" not in response.headers
    with database.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM auth_sessions").fetchone()["n"] == 0


def test_csrf_protection(client):
    assert client.post("/api/auth/logout", headers={"X-Requested-With": ""}).status_code == 403
    assert client.post("/api/auth/logout", headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/auth/me").status_code == 200
    result = client.options("/api/auth/login", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type,x-requested-with"})
    assert result.status_code == 200
    assert result.headers["access-control-allow-credentials"] == "true"


def test_cookie_hashing_rotation_and_restart(database, monkeypatch):
    from app.auth import COOKIE, token_hash, verify_password
    monkeypatch.setenv("COOKIE_SECURE", "true")
    with TestClient(create_app(database), base_url="https://testserver", headers={"X-Requested-With": "FraudShield"}) as client:
        credentials = {"username": "analyst", "password": "test-password-123"}
        result = client.post("/api/auth/login", json=credentials)
        assert result.status_code == 200
        cookie = result.headers["set-cookie"].lower()
        assert all(flag in cookie for flag in ["httponly", "secure", "samesite=strict", "max-age=28800"])
        old_token = client.cookies.get(COOKIE)
        with database.connect() as conn:
            saved = conn.execute("SELECT * FROM auth_sessions").fetchone()
            assert saved["token_hash"] == token_hash(old_token) and saved["token_hash"] != old_token
            encoded = conn.execute("SELECT password_hash FROM app_users WHERE username = 'analyst'").fetchone()["password_hash"]
            assert credentials["password"] not in encoded and verify_password(credentials["password"], encoded)
        client.post("/api/auth/login", json=credentials)
        assert AuthStore(database).user(old_token) is None
        cookies = client.cookies
    with TestClient(create_app(database), base_url="https://testserver", cookies=cookies) as restarted:
        assert restarted.get("/api/auth/me").json() == {"username": "analyst", "role": "analyst"}


@pytest.mark.parametrize("change", ["expire", "disable", "logout"])
def test_revocation_closes_existing_websocket(client, database, change):
    from starlette.websockets import WebSocketDisconnect
    with client.websocket_connect("/ws/events") as socket:
        socket.receive_json()
        if change == "logout":
            assert client.post("/api/auth/logout").status_code == 200
        else:
            with database.connect() as conn:
                if change == "expire":
                    conn.execute("UPDATE auth_sessions SET expires_at = now() - interval '1 second'")
                else:
                    conn.execute("UPDATE app_users SET active = false WHERE username = 'analyst'")
        assert client.get("/api/auth/me").status_code == 401
        with pytest.raises(WebSocketDisconnect) as denied:
            socket.receive_json()
        assert denied.value.code == 1008


def test_role_change_and_forged_actor(client, database):
    client.post("/api/transactions", json=PAYLOAD)
    path = "/api/transactions/test-1/feedback"
    assert client.put(path, json=review_payload(actor="someone-else")).status_code == 422
    for assignee in ["missing", "viewer"]:
        assert client.put(path, json=review_payload(assigned_to=assignee)).status_code == 422
    assert client.put(path, json=review_payload()).status_code == 200
    entry = client.get("/api/audit").json()[0]
    assert entry["actor"] == "analyst" and entry["actor_verified"] is True
    with database.connect() as conn:
        conn.execute("UPDATE app_users SET role = 'viewer' WHERE username = 'analyst'")
    assert client.get("/api/auth/me").json()["role"] == "viewer"
    assert client.put(path, json=review_payload(expected_version=1)).status_code == 403


def test_login_rate_limit_survives_restart_and_expires(database):
    credentials = {"username": "analyst", "password": "wrong-password"}
    with TestClient(create_app(database), headers={"X-Requested-With": "FraudShield"}) as client:
        for _ in range(10):
            assert client.post("/api/auth/login", json=credentials).status_code == 401
        assert client.post("/api/auth/login", json=credentials).status_code == 429
    with TestClient(create_app(database), headers={"X-Requested-With": "FraudShield"}) as client:
        assert client.post("/api/auth/login", json=credentials).status_code == 429
        with database.connect() as conn:
            conn.execute("UPDATE login_attempts SET window_start = now() - interval '16 minutes'")
        assert client.post("/api/auth/login", json={**credentials, "password": "test-password-123"}).status_code == 200


def test_ip_limit_bounds_unknown_user_attempts(database):
    auth = AuthStore(database)
    assert all(auth.allowed_attempt(f"missing-{i}", "same-ip") for i in range(50))
    assert not auth.allowed_attempt("another-user", "same-ip")
    assert auth.allowed_attempt("another-user", "different-ip")


def test_simulator_stream_replay_conflict_and_websocket(database):
    from simulator.run import ApiClient, SimulatorError, send_stream, transactions
    with TestClient(create_app(database), headers={"X-Requested-With": "FraudShield"}) as http:
        simulator = ApiClient("http://testserver")

        def request(path, payload):
            response = http.post(path, json=payload)
            return response.status_code, response.json()

        simulator.request = request
        simulator.login("analyst", "test-password-123")
        rows = list(transactions("integration", 42, 12, 1, "mixed"))
        with http.websocket_connect("/ws/events") as socket:
            assert socket.receive_json()["data"]["total"] == 0
            for _ in range(2):
                report = {"created": 0, "replayed": 0}
                send_stream(simulator, iter(rows), 0.1, report, lambda event: None, lambda seconds: None)
                assert report["created"] == (12 if _ == 0 else 0)
                assert report["replayed"] == (0 if _ == 0 else 12)
            snapshot = socket.receive_json()["data"]
            assert snapshot["total"] == 12
            assert {r["transaction"]["transaction_id"] for r in snapshot["transactions"]} == {r["transaction_id"] for r in rows}
        with pytest.raises(SimulatorError, match="different data"):
            simulator.send({**rows[0], "amount": "1.00"})
        assert http.get("/api/dashboard").json()["total"] == 12
        simulator.logout()
        assert http.get("/api/auth/me").status_code == 401
