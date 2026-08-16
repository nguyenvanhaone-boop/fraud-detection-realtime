"""PaySim schema checks and guardrails against feature leakage."""

from collections.abc import Iterable
from typing import Final

import numpy as np
import pandas as pd
from pandas.api.types import (
    is_integer_dtype,
    is_numeric_dtype,
    is_object_dtype,
    is_string_dtype,
)


PAYSIM_COLUMNS: Final[tuple[str, ...]] = (
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
    "isFlaggedFraud",
)

PAYSIM_TRANSACTION_TYPES: Final[frozenset[str]] = frozenset(
    {"CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"}
)

TARGET_COLUMN: Final[str] = "isFraud"
RULE_FLAG_COLUMN: Final[str] = "isFlaggedFraud"
RAW_IDENTIFIER_COLUMNS: Final[frozenset[str]] = frozenset({"nameOrig", "nameDest"})
POST_TRANSACTION_COLUMNS: Final[frozenset[str]] = frozenset(
    {"newbalanceOrig", "newbalanceDest"}
)
BALANCE_COLUMNS: Final[frozenset[str]] = frozenset(
    {"oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"}
)

# These raw fields must not be passed directly into the strict real-time model.
MODEL_EXCLUDED_COLUMNS: Final[frozenset[str]] = frozenset(
    {
        TARGET_COLUMN,
        RULE_FLAG_COLUMN,
        *RAW_IDENTIFIER_COLUMNS,
        *BALANCE_COLUMNS,
    }
)

STRICT_REALTIME_FEATURE_COLUMNS: Final[tuple[str, ...]] = (
    "step",
    "type",
    "amount",
)

_BALANCE_COLUMNS: Final[tuple[str, ...]] = (
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
)
_LABEL_COLUMNS: Final[tuple[str, ...]] = (TARGET_COLUMN, RULE_FLAG_COLUMN)


class PaySimSchemaError(ValueError):
    """Raised when a DataFrame does not match the expected raw PaySim schema."""


class UnsafeFeatureError(ValueError):
    """Raised when raw model features contain leakage or unavailable fields."""


def _is_text_like(dtype: object) -> bool:
    return bool(
        is_object_dtype(dtype)
        or is_string_dtype(dtype)
        or isinstance(dtype, pd.CategoricalDtype)
    )


def validate_paysim_schema(
    frame: pd.DataFrame,
    *,
    allow_extra_columns: bool = False,
) -> None:
    """Validate the raw PaySim schema and inexpensive domain constraints.

    The function intentionally does not enforce balance equations. Such equations
    can expose simulator artifacts and are EDA findings rather than schema rules.
    It also does not require both label classes, so sampled subsets remain valid.

    Raises:
        TypeError: If ``frame`` is not a DataFrame.
        PaySimSchemaError: If any schema or value check fails.
    """

    if not isinstance(frame, pd.DataFrame):
        raise TypeError("frame must be a pandas DataFrame")

    issues: list[str] = []
    actual_columns = set(frame.columns)
    expected_columns = set(PAYSIM_COLUMNS)

    missing = sorted(expected_columns - actual_columns)
    unexpected = sorted(actual_columns - expected_columns)
    if missing:
        issues.append(f"missing columns: {missing}")
    if unexpected and not allow_extra_columns:
        issues.append(f"unexpected columns: {unexpected}")
    if frame.empty:
        issues.append("dataset is empty")

    if missing:
        raise PaySimSchemaError("Invalid PaySim dataset; " + "; ".join(issues))

    if not is_integer_dtype(frame["step"].dtype):
        issues.append("step must have an integer dtype")

    for column in ("amount", *_BALANCE_COLUMNS):
        if not is_numeric_dtype(frame[column].dtype):
            issues.append(f"{column} must have a numeric dtype")

    for column in ("type", *RAW_IDENTIFIER_COLUMNS):
        if not _is_text_like(frame[column].dtype):
            issues.append(f"{column} must have a string or categorical dtype")

    for column in _LABEL_COLUMNS:
        if not is_integer_dtype(frame[column].dtype):
            issues.append(f"{column} must have an integer dtype")

    null_counts = frame.loc[:, list(PAYSIM_COLUMNS)].isna().sum()
    columns_with_nulls = {
        column: int(count) for column, count in null_counts.items() if count > 0
    }
    if columns_with_nulls:
        issues.append(f"null values found: {columns_with_nulls}")

    if is_integer_dtype(frame["step"].dtype) and (frame["step"] <= 0).any():
        issues.append("step must contain positive values")

    for column in ("amount", *_BALANCE_COLUMNS):
        series = frame[column]
        if is_numeric_dtype(series.dtype):
            if not np.isfinite(series.to_numpy(dtype="float64", na_value=np.nan)).all():
                issues.append(f"{column} contains non-finite values")
            if (series < 0).any():
                issues.append(f"{column} contains negative values")

    if _is_text_like(frame["type"].dtype):
        observed_types = set(frame["type"].dropna().astype("string").unique())
        unknown_types = sorted(observed_types - PAYSIM_TRANSACTION_TYPES)
        if unknown_types:
            issues.append(f"unknown transaction types: {unknown_types}")

    for column in _LABEL_COLUMNS:
        if is_integer_dtype(frame[column].dtype):
            observed_labels = set(frame[column].dropna().unique())
            invalid_labels = sorted(observed_labels - {0, 1})
            if invalid_labels:
                issues.append(f"{column} contains non-binary values: {invalid_labels}")

    if issues:
        raise PaySimSchemaError("Invalid PaySim dataset; " + "; ".join(issues))


def validate_model_feature_columns(
    columns: Iterable[str],
    *,
    allowed_derived_columns: Iterable[str] = (),
) -> None:
    """Reject raw columns that are unsafe for the strict real-time model.

    Raw account identifiers may be used to calculate past-only aggregates, but
    they must not be encoded directly. Raw PaySim balances are excluded from the
    main model because cancellation behavior can create simulator artifacts.
    Derived feature names must be explicitly registered by the feature pipeline;
    this prevents typos and undocumented future-data proxies from passing silently.
    """

    feature_columns = tuple(columns)
    if not feature_columns:
        raise UnsafeFeatureError("model feature list must not be empty")

    duplicates = sorted(
        {column for column in feature_columns if feature_columns.count(column) > 1}
    )
    if duplicates:
        raise UnsafeFeatureError(f"duplicate model features: {duplicates}")

    forbidden = sorted(set(feature_columns) & MODEL_EXCLUDED_COLUMNS)
    if forbidden:
        raise UnsafeFeatureError(
            "unsafe raw model features: "
            f"{forbidden}; labels, rule flags, direct identifiers, and "
            "raw PaySim balances are excluded"
        )

    allowed_derived = set(allowed_derived_columns)
    unsafe_registered = sorted(allowed_derived & set(PAYSIM_COLUMNS))
    if unsafe_registered:
        raise UnsafeFeatureError(
            f"raw PaySim columns cannot be registered as derived: {unsafe_registered}"
        )

    allowed = set(STRICT_REALTIME_FEATURE_COLUMNS) | allowed_derived
    unregistered = sorted(set(feature_columns) - allowed)
    if unregistered:
        raise UnsafeFeatureError(
            f"unregistered model features: {unregistered}; derived features must "
            "be explicitly listed in allowed_derived_columns"
        )
