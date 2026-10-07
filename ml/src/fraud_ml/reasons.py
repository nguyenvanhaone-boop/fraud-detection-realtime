"""Deterministic risk labels and reason codes for offline model inspection."""

from __future__ import annotations

from typing import Sequence

import numpy as np


class RiskPolicyError(ValueError):
    """Raised when a score or operational threshold policy is invalid."""


def _unit_interval(value: float, label: str) -> float:
    """Parse a scalar policy value without accepting booleans as numbers."""
    if isinstance(value, (bool, np.bool_, str, bytes, complex, np.complexfloating)) or not np.isscalar(value):
        raise RiskPolicyError(f"{label} must be a numeric scalar")
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise RiskPolicyError(f"{label} must be a numeric scalar") from exc
    if not np.isfinite(parsed) or not 0.0 <= parsed <= 1.0:
        raise RiskPolicyError(f"{label} must be finite and within [0, 1]")
    return parsed


def risk_score(model_score: float) -> float:
    """Convert an uncalibrated [0, 1] ranking score to a display score [0, 100]."""
    return round(_unit_interval(model_score, "model score") * 100.0, 2)


def classify_score(model_score: float, *, review_threshold: float, block_threshold: float | None = None) -> str:
    """Apply explicit thresholds without inventing an operational policy."""
    score = _unit_interval(model_score, "model score")
    review = _unit_interval(review_threshold, "review threshold")
    if block_threshold is not None:
        block = _unit_interval(block_threshold, "block threshold")
        if block <= review:
            raise RiskPolicyError("block threshold must be greater than review and within (0, 1]")
    if block_threshold is not None and score >= block:
        return "BLOCK_SIMULATED"
    if score >= review:
        return "REVIEW"
    return "APPROVE"


def linear_reason_codes(feature_names: Sequence[str], feature_values: Sequence[float], coefficients: Sequence[float], *, top_k: int = 3) -> list[dict[str, float | str]]:
    """Return highest positive linear contributions as non-causal reason codes."""
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 20:
        raise RiskPolicyError("top_k must be between 1 and 20")
    names = tuple(str(name) for name in feature_names)
    values = np.asarray(feature_values, dtype=np.float64)
    weights = np.asarray(coefficients, dtype=np.float64)
    if not names or len(set(names)) != len(names):
        raise RiskPolicyError("feature names must be non-empty and unique")
    if values.ndim != 1 or weights.ndim != 1 or len(names) != len(values) or len(names) != len(weights):
        raise RiskPolicyError("feature names, values and coefficients must have equal width")
    if not np.isfinite(values).all() or not np.isfinite(weights).all():
        raise RiskPolicyError("feature values and coefficients must be finite")
    with np.errstate(over="ignore", invalid="ignore"):
        contributions = values * weights
    if not np.isfinite(contributions).all():
        raise RiskPolicyError("linear contributions must be finite")
    candidates = [(index, float(value)) for index, value in enumerate(contributions) if value > 0.0]
    candidates.sort(key=lambda item: (-item[1], names[item[0]]))
    return [{"code": _reason_code(names[index]), "feature": names[index], "contribution": value} for index, value in candidates[: int(top_k)]]


def _reason_code(feature_name: str) -> str:
    return f"MODEL_{feature_name.upper()}_INCREASES_SCORE"
