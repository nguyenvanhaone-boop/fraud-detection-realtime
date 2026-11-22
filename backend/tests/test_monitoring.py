"""MLOPS-03: Prometheus exposition at GET /metrics (DEC-024)."""
import sys

from fastapi.testclient import TestClient
from prometheus_client.parser import text_string_to_metric_families

from app.main import create_app
from test_api import database, client, LoggedInClient, PAYLOAD


def samples(response):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["cache-control"] == "no-store"
    return {(s.name, tuple(sorted(s.labels.items()))): s.value
            for family in text_string_to_metric_families(response.text) for s in family.samples}


def value(metrics, name, **labels):
    return metrics.get((name, tuple(sorted(labels.items()))), 0.0)


def test_metrics_is_public_and_exposes_model_and_process(database):
    with TestClient(create_app(database)) as anonymous:
        assert anonymous.get("/api/metrics").status_code == 401  # JSON contract stays protected
        response = anonymous.get("/metrics")
        metrics = samples(response)
        info = [labels for (name, labels), v in metrics.items() if name == "fraud_api_model_info" and v == 1]
        assert len(info) == 1
        info = dict(info[0])
        assert info["scoring_mode"] == "baseline" and info["decision_policy"] == "disabled"
        assert info["model_sha256"] == anonymous.app.state.scoring.model_hash
        assert value(metrics, "fraud_api_ingest_window_samples") == 0
        if sys.platform.startswith("linux"):
            # CPU/RAM panels rely on the process collector inside the container.
            assert value(metrics, "process_resident_memory_bytes") > 0
            assert ("process_cpu_seconds_total", ()) in metrics
        assert value(metrics, "fraud_api_http_requests_total",
                     method="GET", route="/api/metrics", status="401") == 1


def test_ingest_replay_and_route_labels(client):
    assert client.post("/api/transactions", json=PAYLOAD).status_code == 201
    assert client.post("/api/transactions", json=PAYLOAD).status_code == 200
    assert client.post("/api/transactions", json={**PAYLOAD, "amount": "-1"}).status_code == 422
    assert client.get("/api/transactions/test-1").status_code == 200
    assert client.get("/no-such-path").status_code == 404
    response = client.get("/metrics")
    assert "test-1" not in response.text  # IDs never become label values
    metrics = samples(response)
    assert value(metrics, "fraud_api_transactions_scored_total", decision="NONE", scoring_mode="baseline") == 1
    assert value(metrics, "fraud_api_transactions_replayed_total") == 1
    assert value(metrics, "fraud_api_ingest_duration_seconds_count") == 1
    assert value(metrics, "fraud_api_ingest_window_samples") == 1
    assert value(metrics, "fraud_api_ingest_window_p95_milliseconds") > 0
    assert value(metrics, "fraud_api_http_requests_total",
                 method="POST", route="/api/transactions", status="201") == 1
    assert value(metrics, "fraud_api_http_requests_total",
                 method="POST", route="/api/transactions", status="422") == 1
    assert value(metrics, "fraud_api_http_requests_total",
                 method="GET", route="/api/transactions/{transaction_id}", status="200") == 1
    assert value(metrics, "fraud_api_http_requests_total",
                 method="GET", route="unmatched", status="404") == 1
    # The JSON metrics contract is unchanged and agrees with the exported window.
    latency = client.get("/api/metrics").json()["latency"]
    assert latency["sample_count"] == 1
    assert latency["p95_ms"] == value(metrics, "fraud_api_ingest_window_p95_milliseconds")


def test_alert_decisions_are_counted(database, monkeypatch):
    monkeypatch.setenv("DECISION_POLICY", "demo")
    monkeypatch.setenv("DEMO_REVIEW_THRESHOLD", "0")
    monkeypatch.setenv("DEMO_BLOCK_THRESHOLD", "1")
    with LoggedInClient(create_app(database)) as api:
        assert api.post("/api/transactions", json=PAYLOAD).json()["decision"] == "REVIEW"
        metrics = samples(api.get("/metrics"))
        assert value(metrics, "fraud_api_transactions_scored_total", decision="REVIEW", scoring_mode="baseline") == 1
        assert value(metrics, "fraud_api_transactions_scored_total", decision="NONE", scoring_mode="baseline") == 0
        info = [dict(labels) for (name, labels), v in metrics.items() if name == "fraud_api_model_info"]
        assert info[0]["decision_policy"] == "demo"
