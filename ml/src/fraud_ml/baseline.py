"""Portable NumPy scorer for the Logistic Regression baseline."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np


LOGISTIC_BASELINE_VERSION = "paysim-logistic-baseline-v1"


def balanced_class_weights(total_rows: int, positive_rows: int) -> dict[int, float]:
    """Return sklearn-compatible balanced weights using train counts only."""

    total = int(total_rows)
    positive = int(positive_rows)
    negative = total - positive
    if total <= 0 or positive <= 0 or negative <= 0:
        raise ValueError("class weights require positive counts for both classes")
    return {
        0: total / (2.0 * negative),
        1: total / (2.0 * positive),
    }


@dataclass(frozen=True)
class PortableLogisticScorer:
    """Small, inspectable logistic scorer that does not require scikit-learn."""

    feature_names: tuple[str, ...]
    coefficients: tuple[float, ...]
    intercept: float
    threshold: float

    def __post_init__(self) -> None:
        if not self.feature_names or len(set(self.feature_names)) != len(
            self.feature_names
        ):
            raise ValueError("feature names must be non-empty and unique")
        if len(self.coefficients) != len(self.feature_names):
            raise ValueError("coefficient width must match feature contract")
        numeric = np.asarray((*self.coefficients, self.intercept), dtype=np.float64)
        if not np.isfinite(numeric).all():
            raise ValueError("model coefficients and intercept must be finite")
        if not np.isfinite(self.threshold) or not 0.0 <= self.threshold <= 1.0:
            raise ValueError("model threshold must be finite and within [0, 1]")

    @classmethod
    def from_components(
        cls,
        *,
        feature_names: Sequence[str],
        coefficients: Sequence[float],
        intercept: float,
        threshold: float,
    ) -> "PortableLogisticScorer":
        return cls(
            feature_names=tuple(str(value) for value in feature_names),
            coefficients=tuple(float(value) for value in coefficients),
            intercept=float(intercept),
            threshold=float(threshold),
        )

    def _validated_matrix(self, matrix: np.ndarray) -> np.ndarray:
        values = np.asarray(matrix)
        if values.ndim != 2 or values.shape[1] != len(self.feature_names):
            raise ValueError(
                "feature matrix must be two-dimensional and match model width"
            )
        if not np.issubdtype(values.dtype, np.number):
            raise TypeError("feature matrix must be numeric")
        numeric = values.astype(np.float64, copy=False)
        if not np.isfinite(numeric).all():
            raise ValueError("feature matrix must contain only finite values")
        return numeric

    def decision_function(self, matrix: np.ndarray) -> np.ndarray:
        values = self._validated_matrix(matrix)
        coefficients = np.asarray(self.coefficients, dtype=np.float64)
        return values @ coefficients + self.intercept

    def predict_score(self, matrix: np.ndarray) -> np.ndarray:
        """Return the positive-class weighted-model score via a stable sigmoid."""

        logits = self.decision_function(matrix)
        scores = np.empty_like(logits, dtype=np.float64)
        non_negative = logits >= 0
        scores[non_negative] = 1.0 / (1.0 + np.exp(-logits[non_negative]))
        exponent = np.exp(logits[~non_negative])
        scores[~non_negative] = exponent / (1.0 + exponent)
        return scores

    def predict(self, matrix: np.ndarray) -> np.ndarray:
        return self.predict_score(matrix).__ge__(self.threshold).astype(np.int8)

    def to_dict(self) -> dict[str, object]:
        return {
            "version": LOGISTIC_BASELINE_VERSION,
            "model_type": "binary_logistic_regression",
            "classes": [0, 1],
            "feature_names": list(self.feature_names),
            "coefficients": list(self.coefficients),
            "intercept": self.intercept,
            "threshold": self.threshold,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, object],
        *,
        expected_feature_names: Sequence[str] | None = None,
    ) -> "PortableLogisticScorer":
        if payload.get("version") != LOGISTIC_BASELINE_VERSION:
            raise ValueError("unsupported logistic baseline version")
        if payload.get("model_type") != "binary_logistic_regression":
            raise ValueError("unsupported model type")
        if payload.get("classes") != [0, 1]:
            raise ValueError("logistic baseline classes must be [0, 1]")
        required = {"feature_names", "coefficients", "intercept", "threshold"}
        missing = sorted(required - set(payload))
        if missing:
            raise ValueError(f"model artifact is missing fields: {missing}")

        raw_names = payload["feature_names"]
        raw_coefficients = payload["coefficients"]
        if not isinstance(raw_names, (list, tuple)) or not isinstance(
            raw_coefficients, (list, tuple)
        ):
            raise ValueError("feature names and coefficients must be ordered lists")
        scorer = cls.from_components(
            feature_names=raw_names,
            coefficients=raw_coefficients,
            intercept=float(payload["intercept"]),
            threshold=float(payload["threshold"]),
        )
        if expected_feature_names is not None and scorer.feature_names != tuple(
            expected_feature_names
        ):
            raise ValueError("model feature contract does not match preprocessor")
        return scorer

    @classmethod
    def load_artifact_json(
        cls,
        path: str | Path,
        *,
        expected_feature_names: Sequence[str] | None = None,
        expected_preprocessor_sha256: str | None = None,
        expected_temporal_split_sha256: str | None = None,
    ) -> "PortableLogisticScorer":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(payload, Mapping) or not isinstance(
            payload.get("model"), Mapping
        ):
            raise ValueError("logistic artifact root must contain a model object")
        expected_hashes = {
            "preprocessor_sha256": expected_preprocessor_sha256,
            "temporal_split_sha256": expected_temporal_split_sha256,
        }
        if any(value is not None for value in expected_hashes.values()):
            contracts = payload.get("contracts")
            if not isinstance(contracts, Mapping):
                raise ValueError("logistic artifact is missing contract hashes")
            for field, expected in expected_hashes.items():
                if expected is not None and str(contracts.get(field, "")).upper() != str(
                    expected
                ).upper():
                    raise ValueError(f"logistic artifact {field} does not match")
        return cls.from_dict(
            payload["model"], expected_feature_names=expected_feature_names
        )
