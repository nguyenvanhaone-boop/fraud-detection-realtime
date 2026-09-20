from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


ML_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ML_ROOT.parent
sys.path.insert(0, str(ML_ROOT / "src"))

from fraud_ml import (  # noqa: E402
    FeatureValidationError,
    StreamingPreprocessor,
    assign_temporal_split,
    build_stateless_features,
    derive_temporal_split_plan,
    iter_paysim_csv,
)


def raw_feature_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "step": [1, 2, 25, 169],
            "type": ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT"],
            "amount": [0.0, 9.0, 99.0, 999.0],
        }
    )


def test_temporal_plan_targets_rows_without_splitting_steps() -> None:
    counts = {step: 10 for step in range(1, 13)}

    plan = derive_temporal_split_plan(
        counts,
        normal_end_step=10,
        max_step=12,
    )

    assert (plan.train.start, plan.train.end) == (1, 7)
    assert (plan.validation.start, plan.validation.end) == (8, 8)
    assert (plan.test.start, plan.test.end) == (9, 10)
    assert plan.stress is not None
    assert (plan.stress.start, plan.stress.end) == (11, 12)


def test_temporal_assignment_is_exclusive_and_preserves_step_groups() -> None:
    counts = {step: 10 for step in range(1, 13)}
    plan = derive_temporal_split_plan(counts, normal_end_step=10, max_step=12)
    steps = pd.Series([1, 7, 8, 9, 10, 11, 12, 12])

    assigned = assign_temporal_split(steps, plan)

    assert assigned.tolist() == [
        "train",
        "train",
        "validation",
        "test",
        "test",
        "stress",
        "stress",
        "stress",
    ]
    assert assigned.groupby(steps).nunique().max() == 1


def test_temporal_assignment_rejects_outside_steps() -> None:
    plan = derive_temporal_split_plan(
        {step: 1 for step in range(1, 6)},
        normal_end_step=5,
    )

    with pytest.raises(ValueError, match="outside temporal split plan"):
        assign_temporal_split(pd.Series([1, 6]), plan)


def test_stateless_features_use_only_safe_raw_fields() -> None:
    frame = raw_feature_frame()
    frame["isFraud"] = [1, 0, 0, 0]
    frame["newbalanceOrig"] = [0.0, 1.0, 2.0, 3.0]

    features = build_stateless_features(frame)

    assert list(features.columns) == [
        "amount_log1p",
        "hour_sin",
        "hour_cos",
        "weekday_sin",
        "weekday_cos",
        "type",
    ]
    assert features.loc[0, "amount_log1p"] == pytest.approx(0.0)
    assert features.loc[0, "hour_sin"] == pytest.approx(0.0)
    assert features.loc[0, "hour_cos"] == pytest.approx(1.0)
    assert "isFraud" not in features and "newbalanceOrig" not in features


@pytest.mark.parametrize(
    ("column", "bad_value", "message"),
    [
        ("step", 0, "positive integers"),
        ("amount", -1.0, "non-negative"),
        ("type", "WIRE", "unknown transaction types"),
    ],
)
def test_stateless_feature_validation(
    column: str, bad_value: object, message: str
) -> None:
    frame = raw_feature_frame()
    frame.loc[0, column] = bad_value

    with pytest.raises(FeatureValidationError, match=message):
        build_stateless_features(frame)


def test_streaming_preprocessor_is_chunk_invariant_and_train_only() -> None:
    train = raw_feature_frame()
    one_chunk = StreamingPreprocessor().partial_fit(train).finalize()
    two_chunks = StreamingPreprocessor()
    two_chunks.partial_fit(train.iloc[:2])
    two_chunks.partial_fit(train.iloc[2:])
    two_chunks.finalize()

    np.testing.assert_allclose(one_chunk.numeric_mean, two_chunks.numeric_mean)
    np.testing.assert_allclose(one_chunk.numeric_scale, two_chunks.numeric_scale)
    np.testing.assert_allclose(one_chunk.transform(train), two_chunks.transform(train))

    mean_before = two_chunks.numeric_mean
    two_chunks.transform(
        pd.DataFrame({"step": [300], "type": ["PAYMENT"], "amount": [1e9]})
    )
    np.testing.assert_array_equal(two_chunks.numeric_mean, mean_before)


def test_single_transaction_transform_matches_batch_transform() -> None:
    train = raw_feature_frame()
    preprocessor = StreamingPreprocessor().partial_fit(train).finalize()

    batch_output = preprocessor.transform(train)
    for position in range(len(train)):
        single_output = preprocessor.transform(train.iloc[[position]])
        np.testing.assert_allclose(single_output[0], batch_output[position])


def test_streaming_preprocessor_rejects_valid_but_unseen_type() -> None:
    train = pd.DataFrame(
        {"step": [1, 2], "type": ["PAYMENT", "TRANSFER"], "amount": [1.0, 2.0]}
    )
    preprocessor = StreamingPreprocessor().partial_fit(train).finalize()

    with pytest.raises(ValueError, match="unseen during training"):
        preprocessor.transform(
            pd.DataFrame({"step": [3], "type": ["CASH_OUT"], "amount": [3.0]})
        )


def test_preprocessor_json_round_trip(tmp_path: Path) -> None:
    train = raw_feature_frame()
    expected = StreamingPreprocessor().partial_fit(train).finalize()
    state_path = tmp_path / "preprocessor.json"
    expected.save_json(state_path)
    assert b"\r" not in state_path.read_bytes()

    loaded = StreamingPreprocessor.load_json(state_path)

    assert loaded.feature_names_out() == expected.feature_names_out()
    expected_batch = expected.transform(train)
    loaded_batch = loaded.transform(train)
    loaded_singles = np.vstack(
        [loaded.transform(train.iloc[[position]]) for position in range(len(train))]
    )
    np.testing.assert_allclose(loaded_batch, expected_batch)
    np.testing.assert_allclose(loaded_singles, expected_batch)


@pytest.mark.parametrize(
    ("field", "bad_value", "message"),
    [
        ("fitted_on", "all_splits", "train only"),
        ("numeric_mean", [float("nan")] * 5, "finite"),
        ("numeric_scale", [float("inf")] * 5, "finite"),
        ("type_categories", ["PAYMENT", "PAYMENT"], "category contract"),
        ("type_categories", ["WIRE"], "category contract"),
        ("output_features", ["amount_log1p"], "output feature contract"),
    ],
)
def test_preprocessor_rejects_corrupt_or_stale_artifact(
    field: str, bad_value: object, message: str
) -> None:
    payload = StreamingPreprocessor().partial_fit(raw_feature_frame()).finalize().to_dict()
    payload[field] = bad_value

    with pytest.raises(ValueError, match=message):
        StreamingPreprocessor.from_dict(payload)


def test_chunked_loader_respects_columns_and_chunk_size(tmp_path: Path) -> None:
    csv_path = tmp_path / "subset.csv"
    frame = raw_feature_frame()
    frame["isFraud"] = [0, 0, 1, 0]
    frame.to_csv(csv_path, index=False)

    chunks = list(
        iter_paysim_csv(
            csv_path,
            columns=("step", "amount", "isFraud"),
            chunk_size=3,
        )
    )

    assert [len(chunk) for chunk in chunks] == [3, 1]
    assert list(chunks[0].columns) == ["step", "amount", "isFraud"]


def test_ml02_cli_generates_train_only_manifest(tmp_path: Path) -> None:
    rows = []
    transaction_types = ["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"]
    for step in range(1, 13):
        for offset, transaction_type in enumerate(transaction_types):
            is_stress = step >= 11
            rows.append(
                {
                    "step": step,
                    "type": transaction_type,
                    "amount": float(step * 100 + offset),
                    "isFraud": int(
                        is_stress
                        or (
                            transaction_type == "TRANSFER"
                            and step in {3, 6, 8, 9}
                        )
                    ),
                }
            )
    csv_path = tmp_path / "paysim-small.csv"
    manifest_path = tmp_path / "manifest.json"
    preprocessor_path = tmp_path / "preprocessor.json"
    report_path = tmp_path / "report.md"
    pd.DataFrame(rows).to_csv(csv_path, index=False)

    subprocess.run(
        [
            sys.executable,
            str(ML_ROOT / "scripts" / "prepare_ml02.py"),
            "--data",
            str(csv_path),
            "--manifest",
            str(manifest_path),
            "--preprocessor",
            str(preprocessor_path),
            "--report",
            str(report_path),
            "--chunk-size",
            "7",
            "--train-ratio",
            "0.60",
            "--validation-ratio",
            "0.20",
        ],
        cwd=PROJECT_ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    state = json.loads(preprocessor_path.read_text(encoding="utf-8"))
    assert manifest["dataset"]["normal_end_step"] == 10
    assert manifest["plan"]["target_ratios"] == {
        "train": 0.6,
        "validation": 0.2,
        "test": 0.2,
    }
    assert manifest["plan"]["ranges"]["stress"] == {
        "name": "stress",
        "start": 11,
        "end": 12,
    }
    assert manifest["splits"]["stress"]["rows"] == 10
    assert manifest["splits"]["stress"]["fraud"] == 10
    assert state["fitted_on"] == "train_only"
    assert state["fitted_row_count"] == manifest["splits"]["train"]["rows"]
    assert report_path.is_file()
    report = report_path.read_text(encoding="utf-8")
    assert "train 60.00%, validation 20.00%, test 20.00%" in report
    assert f"`{manifest_path.resolve()}`" in report
    assert f"`{preprocessor_path.resolve()}`" in report


def test_committed_ml02_artifacts_match_expected_paysim_contract() -> None:
    config_dir = ML_ROOT / "config"
    manifest = json.loads(
        (config_dir / "temporal_split_v1.json").read_text(encoding="utf-8")
    )
    preprocessor = json.loads(
        (config_dir / "preprocessor_v1.json").read_text(encoding="utf-8")
    )

    assert manifest["plan"]["ranges"] == {
        "train": {"name": "train", "start": 1, "end": 323},
        "validation": {"name": "validation", "start": 324, "end": 377},
        "test": {"name": "test", "start": 378, "end": 718},
        "stress": {"name": "stress", "start": 719, "end": 743},
    }
    assert {
        name: (values["rows"], values["fraud"])
        for name, values in manifest["splits"].items()
    } == {
        "train": (4_463_587, 3_643),
        "validation": (943_289, 560),
        "test": (955_448, 3_714),
        "stress": (296, 296),
    }
    assert preprocessor["fitted_on"] == "train_only"
    assert preprocessor["fitted_row_count"] == 4_463_587
