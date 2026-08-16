"""Leakage-safe stateless features shared by offline and online scoring."""

from __future__ import annotations

from typing import Final

import numpy as np
import pandas as pd

from .schema import PAYSIM_TRANSACTION_TYPES, validate_model_feature_columns


SAFE_RAW_FEATURE_COLUMNS: Final[tuple[str, ...]] = ("step", "type", "amount")
NUMERIC_FEATURE_COLUMNS: Final[tuple[str, ...]] = (
    "amount_log1p",
    "hour_sin",
    "hour_cos",
    "weekday_sin",
    "weekday_cos",
)
CATEGORICAL_FEATURE_COLUMNS: Final[tuple[str, ...]] = ("type",)
STATELESS_FEATURE_COLUMNS: Final[tuple[str, ...]] = (
    *NUMERIC_FEATURE_COLUMNS,
    *CATEGORICAL_FEATURE_COLUMNS,
)


class FeatureValidationError(ValueError):
    """Raised when raw scoring fields cannot produce safe features."""


def build_stateless_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Create deterministic features available before a transaction decision.

    This function intentionally ignores every other raw PaySim column. The same
    transformation can therefore run in offline training and in the online worker.
    """

    if not isinstance(frame, pd.DataFrame):
        raise TypeError("frame must be a pandas DataFrame")
    missing = sorted(set(SAFE_RAW_FEATURE_COLUMNS) - set(frame.columns))
    if missing:
        raise FeatureValidationError(f"missing safe raw feature columns: {missing}")
    validate_model_feature_columns(SAFE_RAW_FEATURE_COLUMNS)

    step = pd.to_numeric(frame["step"], errors="coerce")
    amount = pd.to_numeric(frame["amount"], errors="coerce")
    transaction_type = frame["type"].astype("string")

    issues: list[str] = []
    if step.isna().any() or not np.isfinite(step.to_numpy(dtype=float)).all():
        issues.append("step must be finite numeric")
    elif (step % 1 != 0).any() or (step <= 0).any():
        issues.append("step must contain positive integers")
    if amount.isna().any() or not np.isfinite(amount.to_numpy(dtype=float)).all():
        issues.append("amount must be finite numeric")
    elif (amount < 0).any():
        issues.append("amount must be non-negative")
    if transaction_type.isna().any():
        issues.append("type must not be null")
    else:
        unknown_types = sorted(
            set(transaction_type.unique()) - set(PAYSIM_TRANSACTION_TYPES)
        )
        if unknown_types:
            issues.append(f"unknown transaction types: {unknown_types}")
    if issues:
        raise FeatureValidationError("; ".join(issues))

    zero_based_hour = (step.astype("int64") - 1) % 24
    zero_based_day = (step.astype("int64") - 1) // 24
    hour_angle = 2 * np.pi * zero_based_hour / 24
    weekday_angle = 2 * np.pi * (zero_based_day % 7) / 7

    features = pd.DataFrame(
        {
            "amount_log1p": np.log1p(amount.astype("float64")),
            "hour_sin": np.sin(hour_angle),
            "hour_cos": np.cos(hour_angle),
            "weekday_sin": np.sin(weekday_angle),
            "weekday_cos": np.cos(weekday_angle),
            "type": transaction_type,
        },
        index=frame.index,
    )
    return features.loc[:, list(STATELESS_FEATURE_COLUMNS)]
