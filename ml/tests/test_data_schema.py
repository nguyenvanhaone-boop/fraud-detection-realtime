from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest


ML_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ML_ROOT.parent
sys.path.insert(0, str(ML_ROOT / "src"))

from fraud_ml import (  # noqa: E402
    PaySimSchemaError,
    UnsafeFeatureError,
    load_paysim_csv,
    validate_model_feature_columns,
    validate_paysim_schema,
)


def valid_paysim_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "step": pd.Series([1, 2], dtype="int16"),
            "type": pd.Series(["PAYMENT", "TRANSFER"], dtype="category"),
            "amount": [25.0, 900.0],
            "nameOrig": pd.Series(["C100", "C200"], dtype="string"),
            "oldbalanceOrg": [100.0, 900.0],
            "newbalanceOrig": [75.0, 0.0],
            "nameDest": pd.Series(["M300", "C400"], dtype="string"),
            "oldbalanceDest": [0.0, 50.0],
            "newbalanceDest": [25.0, 950.0],
            "isFraud": pd.Series([0, 1], dtype="int8"),
            "isFlaggedFraud": pd.Series([0, 0], dtype="int8"),
        }
    )


def test_valid_paysim_schema_passes() -> None:
    validate_paysim_schema(valid_paysim_frame())


def test_missing_column_is_reported() -> None:
    frame = valid_paysim_frame().drop(columns="amount")

    with pytest.raises(PaySimSchemaError, match="missing columns.*amount"):
        validate_paysim_schema(frame)


@pytest.mark.parametrize(
    ("column", "bad_value", "message"),
    [
        ("step", 0, "step must contain positive values"),
        ("amount", -1.0, "amount contains negative values"),
        ("type", "WIRE", "unknown transaction types"),
        ("isFraud", 2, "isFraud contains non-binary values"),
    ],
)
def test_invalid_domain_values_are_reported(
    column: str, bad_value: object, message: str
) -> None:
    frame = valid_paysim_frame()
    if column == "type":
        # Allow assigning an out-of-vocabulary value to the categorical fixture.
        frame[column] = frame[column].astype("string")
    frame.loc[0, column] = bad_value

    with pytest.raises(PaySimSchemaError, match=message):
        validate_paysim_schema(frame)


def test_loader_uses_canonical_order_and_validates(tmp_path: Path) -> None:
    csv_path = tmp_path / "paysim.csv"
    valid_paysim_frame().to_csv(csv_path, index=False)

    loaded = load_paysim_csv(csv_path)

    assert list(loaded.columns) == list(valid_paysim_frame().columns)
    assert str(loaded["step"].dtype) == "int16"
    assert str(loaded["type"].dtype) == "category"
    assert str(loaded["isFraud"].dtype) == "int8"


def test_loader_rejects_non_positive_nrows(tmp_path: Path) -> None:
    csv_path = tmp_path / "paysim.csv"
    valid_paysim_frame().to_csv(csv_path, index=False)

    with pytest.raises(ValueError, match="nrows must be a positive integer"):
        load_paysim_csv(csv_path, nrows=0)


@pytest.mark.parametrize(
    ("column", "bad_value"),
    [("isFraud", 257), ("isFlaggedFraud", 256)],
)
def test_loader_rejects_label_overflow_before_downcast(
    tmp_path: Path, column: str, bad_value: int
) -> None:
    csv_path = tmp_path / "bad-label.csv"
    frame = valid_paysim_frame()
    frame[column] = frame[column].astype("int64")
    frame.loc[0, column] = bad_value
    frame.to_csv(csv_path, index=False)

    with pytest.raises(PaySimSchemaError, match="non-binary values"):
        load_paysim_csv(csv_path)


def test_loader_preserves_large_positive_step_without_wrapping(tmp_path: Path) -> None:
    csv_path = tmp_path / "large-step.csv"
    frame = valid_paysim_frame()
    frame["step"] = frame["step"].astype("int64")
    frame.loc[0, "step"] = 65_537
    frame.to_csv(csv_path, index=False)

    loaded = load_paysim_csv(csv_path)

    assert int(loaded.loc[0, "step"]) == 65_537
    assert str(loaded["step"].dtype) == "int64"


@pytest.mark.parametrize(
    "unsafe_column",
    [
        "isFraud",
        "isFlaggedFraud",
        "nameOrig",
        "nameDest",
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
    ],
)
def test_model_feature_guard_rejects_unsafe_raw_columns(
    unsafe_column: str,
) -> None:
    with pytest.raises(UnsafeFeatureError, match=unsafe_column):
        validate_model_feature_columns(["step", "amount", unsafe_column])


def test_model_feature_guard_accepts_strict_realtime_features() -> None:
    validate_model_feature_columns(["step", "type", "amount"])


def test_model_feature_guard_rejects_unregistered_derived_feature() -> None:
    with pytest.raises(UnsafeFeatureError, match="unregistered model features"):
        validate_model_feature_columns(["step", "future_label_proxy"])


def test_model_feature_guard_accepts_registered_derived_feature() -> None:
    validate_model_feature_columns(
        ["step", "origin_txn_count_1h"],
        allowed_derived_columns=["origin_txn_count_1h"],
    )


def test_eda_cli_generates_report_and_figures(tmp_path: Path) -> None:
    csv_path = tmp_path / "paysim.csv"
    report_path = tmp_path / "eda.md"
    dictionary_path = tmp_path / "dictionary.md"
    figures_dir = tmp_path / "figures"
    valid_paysim_frame().to_csv(csv_path, index=False)

    environment = os.environ.copy()
    environment["MPLCONFIGDIR"] = str(tmp_path / "matplotlib-cache")
    if sys.platform == "win32":
        environment.setdefault("WINDIR", environment.get("SystemRoot", r"C:\Windows"))

    subprocess.run(
        [
            sys.executable,
            str(ML_ROOT / "scripts" / "run_eda.py"),
            "--data",
            str(csv_path),
            "--report",
            str(report_path),
            "--dictionary",
            str(dictionary_path),
            "--figures-dir",
            str(figures_dir),
            "--chunk-size",
            "1",
            "--legit-sample-size",
            "1",
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    assert report_path.is_file()
    assert dictionary_path.is_file()
    assert "2 / 11" in report_path.read_text(encoding="utf-8")
    assert len(list(figures_dir.glob("*.png"))) == 6
