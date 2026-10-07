"""Bounded per-process latency for successful new transaction requests."""
from collections import deque
from math import ceil
from threading import Lock


class IngestLatency:
    def __init__(self, capacity: int = 1000):
        self.samples = deque(maxlen=capacity)
        self.lock = Lock()

    def observe(self, milliseconds: float) -> None:
        with self.lock:
            self.samples.append(milliseconds)

    def snapshot(self) -> dict:
        with self.lock:
            values = sorted(self.samples)
        return {
            "p95_ms": values[ceil(len(values) * .95) - 1] if values else None,
            "sample_count": len(values), "window_capacity": self.samples.maxlen,
            "source": "server POST /api/transactions HTTP 201; auth + score + persist; "
                      "last 1000 per process since restart; excludes network and WebSocket delay",
        }
