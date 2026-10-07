"""Explicit, opt-in decisions for the simulated banking demo."""
import os

from fraud_ml.reasons import classify_score


class DemoPolicy:
    def __init__(self) -> None:
        self.mode = os.environ.get("DECISION_POLICY", "disabled")
        if self.mode not in {"disabled", "demo"}:
            raise ValueError("DECISION_POLICY must be disabled or demo")
        self.review = self.block = None
        if self.mode == "demo":
            self.review = float(os.environ["DEMO_REVIEW_THRESHOLD"])
            value = os.environ.get("DEMO_BLOCK_THRESHOLD", "")
            self.block = float(value) if value else None
            classify_score(0.0, review_threshold=self.review, block_threshold=self.block)

    def describe(self) -> dict:
        return {"mode": self.mode, "version": "demo-v1" if self.mode == "demo" else None,
                "review_threshold": self.review, "block_threshold": self.block,
                "simulated": True}

    def apply(self, score: float) -> dict:
        return {"decision": None if self.mode == "disabled" else classify_score(
                    score, review_threshold=self.review, block_threshold=self.block),
                "decision_policy": self.describe()}
