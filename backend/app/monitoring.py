"""Prometheus exposition for the API process (MLOPS-03, DEC-024).

Counters are per process since start; Prometheus computes rates and p95 from
them. Labels use route templates, never transaction IDs or payload values.
"""
from prometheus_client import (
    CollectorRegistry, Counter, Gauge, Histogram, CONTENT_TYPE_LATEST,
    GCCollector, PlatformCollector, ProcessCollector, generate_latest,
)
from prometheus_client.core import GaugeMetricFamily
from starlette.routing import Match

# Ingest p95 observed in capacity tests ranged from ~40 ms to ~350 ms.
LATENCY_BUCKETS = (.005, .01, .025, .05, .075, .1, .15, .2, .3, .5, .75, 1, 2.5, 5)
ALERT_DECISIONS = ("REVIEW", "BLOCK_SIMULATED")


class _IngestWindowCollector:
    """Mirrors the nearest-rank p95 already served by GET /api/metrics."""

    def __init__(self, owner):
        self.owner = owner

    def collect(self):
        if self.owner.ingest_latency is None:
            return
        snapshot = self.owner.ingest_latency.snapshot()
        p95 = GaugeMetricFamily(
            "fraud_api_ingest_window_p95_milliseconds",
            "Nearest-rank p95 of the last successful new-transaction requests (same window as /api/metrics)")
        p95.add_metric([], float("nan") if snapshot["p95_ms"] is None else snapshot["p95_ms"])
        count = GaugeMetricFamily(
            "fraud_api_ingest_window_samples", "Samples in the /api/metrics latency window")
        count.add_metric([], snapshot["sample_count"])
        yield p95
        yield count


class ApiMetrics:
    def __init__(self, routes):
        self.routes = routes
        self.ingest_latency = None
        self.registry = registry = CollectorRegistry()
        # CPU/RAM of the API process (reads /proc, so populated on Linux containers).
        ProcessCollector(registry=registry)
        PlatformCollector(registry=registry)
        GCCollector(registry=registry)
        self.requests = Counter(
            "fraud_api_http_requests", "HTTP requests by route template and status",
            ["method", "route", "status"], registry=registry)
        self.request_seconds = Histogram(
            "fraud_api_http_request_duration_seconds", "HTTP request duration by route template",
            ["method", "route"], buckets=LATENCY_BUCKETS, registry=registry)
        self.ingest_seconds = Histogram(
            "fraud_api_ingest_duration_seconds",
            "POST /api/transactions HTTP 201 server time: auth + score + persist",
            buckets=LATENCY_BUCKETS, registry=registry)
        self.scored = Counter(
            "fraud_api_transactions_scored",
            "Newly scored and stored transactions by simulated decision (NONE when policy disabled)",
            ["decision", "scoring_mode"], registry=registry)
        self.replayed = Counter(
            "fraud_api_transactions_replayed",
            "Idempotent replays answered from storage without rescoring", registry=registry)
        self.model_info = Gauge(
            "fraud_api_model_info", "Loaded model and decision policy (value is always 1)",
            ["scoring_mode", "model_version", "model_sha256", "decision_policy"], registry=registry)
        registry.register(_IngestWindowCollector(self))

    def attach(self, scoring, ingest_latency):
        self.model_info.clear()
        policy = scoring.policy.describe()
        self.model_info.labels(
            scoring.mode, str(scoring.metrics()["model_version"]), scoring.model_hash,
            policy["mode"]).set(1)
        self.ingest_latency = ingest_latency

    def route_label(self, scope) -> str:
        for route in self.routes:
            match, _ = route.matches(scope)
            if match == Match.FULL:
                return getattr(route, "path", "unmatched")
        return "unmatched"

    def observe_request(self, scope, method: str, status: int, seconds: float) -> None:
        route = self.route_label(scope)
        self.requests.labels(method, route, str(status)).inc()
        self.request_seconds.labels(method, route).observe(seconds)

    def observe_scored(self, decision, scoring_mode: str) -> None:
        self.scored.labels(decision or "NONE", scoring_mode).inc()

    def render(self) -> tuple[bytes, str]:
        return generate_latest(self.registry), CONTENT_TYPE_LATEST
