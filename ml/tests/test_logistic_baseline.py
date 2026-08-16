from __future__ import annotations

import json
import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression


ML_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ML_ROOT.parent
sys.path.insert(0, str(ML_ROOT / "src"))

from fraud_ml import (  # noqa: E402
    LOGISTIC_BASELINE_VERSION,
    PortableLogisticScorer,
    StreamingPreprocessor,
    balanced_class_weights,
    classification_metrics,
    derive_temporal_split_plan,
    load_split_matrix,
    metrics_at_top_rate,
    select_threshold_for_target_recall,
)


def test_balanced_class_weights_use_only_supplied_counts() -> None:
    weights = balanced_class_weights(100, 4)

    assert weights[0] == pytest.approx(100 / (2 * 96))
    assert weights[1] == pytest.approx(100 / (2 * 4))
    assert (96 * weights[0] + 4 * weights[1]) / 100 == pytest.approx(1.0)

    with pytest.raises(ValueError, match="both classes"):
        balanced_class_weights(100, 0)


def test_portable_scorer_matches_sklearn_single_batch_and_extreme_logits() -> None:
    features = np.array(
        [[-2.0, 0.5], [-1.0, 1.0], [0.5, -0.5], [1.5, 0.25], [3.0, 1.0]],
        dtype=np.float32,
    )
    labels = np.array([0, 0, 0, 1, 1], dtype=np.int8)
    estimator = LogisticRegression(solver="newton-cholesky", l1_ratio=0.0).fit(
        features, labels
    )
    scorer = PortableLogisticScorer.from_components(
        feature_names=("a", "b"),
        coefficients=estimator.coef_[0],
        intercept=estimator.intercept_[0],
        threshold=0.5,
    )

    expected = estimator.predict_proba(features)[:, 1]
    np.testing.assert_allclose(
        scorer.predict_score(features), expected, rtol=1e-6, atol=1e-7
    )
    singles = np.array(
        [scorer.predict_score(features[index : index + 1])[0] for index in range(5)]
    )
    np.testing.assert_allclose(singles, expected, rtol=1e-6, atol=1e-7)

    extreme = PortableLogisticScorer.from_components(
        feature_names=("x",), coefficients=(1.0,), intercept=0.0, threshold=0.5
    ).predict_score(np.array([[-1000.0], [1000.0]]))
    assert np.isfinite(extreme).all()
    assert extreme.tolist() == [0.0, 1.0]


@pytest.mark.parametrize(
    ("field", "bad_value", "message"),
    [
        ("classes", [1, 0], "classes"),
        ("coefficients", [float("nan")], "finite"),
        ("threshold", float("inf"), "threshold"),
        ("feature_names", ["a", "a"], "unique"),
    ],
)
def test_portable_scorer_rejects_corrupt_contract(
    field: str, bad_value: object, message: str
) -> None:
    payload = PortableLogisticScorer.from_components(
        feature_names=("a",), coefficients=(1.0,), intercept=0.0, threshold=0.5
    ).to_dict()
    payload[field] = bad_value

    with pytest.raises(ValueError, match=message):
        PortableLogisticScorer.from_dict(payload)


def test_portable_scorer_rejects_wrong_preprocessor_feature_order() -> None:
    payload = PortableLogisticScorer.from_components(
        feature_names=("a", "b"),
        coefficients=(1.0, 2.0),
        intercept=0.0,
        threshold=0.5,
    ).to_dict()

    with pytest.raises(ValueError, match="preprocessor"):
        PortableLogisticScorer.from_dict(
            payload, expected_feature_names=("b", "a")
        )


def test_validation_threshold_and_metrics_are_consistent() -> None:
    labels = np.array([0, 0, 1, 1], dtype=np.int8)
    scores = np.array([0.1, 0.2, 0.8, 0.9])
    amounts = np.array([1.0, 1.0, 20.0, 80.0])

    selected = select_threshold_for_target_recall(
        labels, scores, target_recall=0.5
    )
    assert selected["value"] == pytest.approx(0.9)
    assert selected["validation_precision"] == pytest.approx(1.0)
    assert selected["validation_recall"] == pytest.approx(0.5)

    metrics = classification_metrics(
        labels, scores, threshold=selected["value"], amounts=amounts
    )
    assert metrics["average_precision_pr_auc"] == pytest.approx(1.0)
    assert metrics["ap_lift_over_prevalence"] == pytest.approx(2.0)
    assert metrics["precision"] == pytest.approx(1.0)
    assert metrics["recall"] == pytest.approx(0.5)
    assert metrics["amount_weighted_recall"] == pytest.approx(0.8)
    assert metrics["confusion_matrix"] == {
        "true_negative": 2,
        "false_positive": 0,
        "false_negative": 1,
        "true_positive": 1,
    }
    top = metrics_at_top_rate(labels, scores, top_rate=0.5)
    assert top["precision"] == pytest.approx(1.0)
    assert top["recall"] == pytest.approx(1.0)

    with pytest.raises(ValueError, match="both classes"):
        classification_metrics(
            np.array([1, 1], dtype=np.int8),
            np.array([0.8, 0.9]),
            threshold=0.5,
        )
    with pytest.raises(ValueError, match="binary"):
        classification_metrics(
            np.array([0.5, 1.5]),
            np.array([0.2, 0.8]),
            threshold=0.5,
        )


def test_split_matrix_preallocates_exact_manifest_rows(tmp_path: Path) -> None:
    rows = []
    types = ["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"]
    for step in range(1, 7):
        for offset, transaction_type in enumerate(types):
            rows.append(
                {
                    "step": step,
                    "type": transaction_type,
                    "amount": float(step * 10 + offset),
                    "isFraud": int(transaction_type == "TRANSFER" and step % 2 == 0),
                }
            )
    frame = pd.DataFrame(rows)
    csv_path = tmp_path / "small.csv"
    frame.to_csv(csv_path, index=False)
    plan = derive_temporal_split_plan(
        {step: 5 for step in range(1, 7)}, normal_end_step=5, max_step=6
    )
    train_raw = frame[frame["step"].between(plan.train.start, plan.train.end)]
    preprocessor = StreamingPreprocessor().partial_fit(train_raw).finalize()
    expected_rows = len(train_raw)

    matrix = load_split_matrix(
        csv_path,
        split_name="train",
        plan=plan,
        preprocessor=preprocessor,
        expected_rows=expected_rows,
        chunk_size=7,
    )

    assert matrix.features.shape == (
        expected_rows,
        len(preprocessor.feature_names_out()),
    )
    assert matrix.features.dtype == np.float32
    assert matrix.labels.tolist() == train_raw["isFraud"].tolist()
    np.testing.assert_allclose(matrix.amounts, train_raw["amount"])

    with pytest.raises(ValueError, match="differs from manifest"):
        load_split_matrix(
            csv_path,
            split_name="train",
            plan=plan,
            preprocessor=preprocessor,
            expected_rows=expected_rows + 1,
            chunk_size=8,
        )


def test_ml03_cli_trains_portable_baseline_without_test_tuning(
    tmp_path: Path,
) -> None:
    rows = []
    types = ["TRANSFER", "CASH_OUT", "PAYMENT", "CASH_IN", "DEBIT"]
    fraud_steps = {2, 4, 6, 8, 9, 10}
    for step in range(1, 13):
        for repeat in range(4):
            for offset, transaction_type in enumerate(types):
                is_stress = step >= 11
                rows.append(
                    {
                        "step": step,
                        "type": transaction_type,
                        "amount": float(50 + step * 3 + repeat * 7 + offset),
                        "isFraud": int(
                            is_stress
                            or (
                                transaction_type == "TRANSFER"
                                and step in fraud_steps
                                and repeat == 0
                            )
                        ),
                    }
                )

    csv_path = tmp_path / "paysim-small.csv"
    manifest_path = tmp_path / "manifest.json"
    preprocessor_path = tmp_path / "preprocessor.json"
    ml02_report = tmp_path / "ml02.md"
    model_path = tmp_path / "model.json"
    report_path = tmp_path / "ml03.md"
    pr_figure = tmp_path / "pr.png"
    coefficient_figure = tmp_path / "coef.png"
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
            str(ml02_report),
            "--chunk-size",
            "23",
        ],
        cwd=PROJECT_ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    subprocess.run(
        [
            sys.executable,
            str(ML_ROOT / "scripts" / "train_logistic_baseline.py"),
            "--data",
            str(csv_path),
            "--manifest",
            str(manifest_path),
            "--preprocessor",
            str(preprocessor_path),
            "--model",
            str(model_path),
            "--report",
            str(report_path),
            "--pr-figure",
            str(pr_figure),
            "--coefficient-figure",
            str(coefficient_figure),
            "--chunk-size",
            "19",
            "--target-recall",
            "0.80",
        ],
        cwd=PROJECT_ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    artifact = json.loads(model_path.read_text(encoding="utf-8"))
    assert artifact["version"] == LOGISTIC_BASELINE_VERSION
    assert artifact["training"]["class_weight_source"] == "train_only_balanced"
    assert artifact["training"]["fit_intercept"] is False
    assert artifact["threshold_selection"]["source"] == "validation_only"
    assert artifact["threshold_selection"]["test_access"] == "after_threshold_locked"
    assert artifact["metrics"]["stress"]["use"] == "artifact_stress_test_only"
    scorer = PortableLogisticScorer.load_artifact_json(model_path)
    assert len(scorer.feature_names) == 10
    assert report_path.is_file() and pr_figure.is_file() and coefficient_figure.is_file()
    report = report_path.read_text(encoding="utf-8")
    assert "![Precision–Recall](pr.png)" in report
    assert "![Hệ số Logistic Regression](coef.png)" in report


def test_committed_ml03_artifact_matches_paysim_contract() -> None:
    config_dir = ML_ROOT / "config"
    artifact_path = config_dir / "logistic_baseline_v1.json"
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))

    def sha256(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest().upper()

    assert artifact["version"] == LOGISTIC_BASELINE_VERSION
    assert artifact["dataset"] == {
        "file": "PS_20174392719_1491204439457_log.csv",
        "sha256": "16910F90577B0D981BF8FF289714510BB89BC71BFF7D3F220F024E287E4EEA6B",
    }
    assert artifact["contracts"]["temporal_split_sha256"] == sha256(
        config_dir / "temporal_split_v1.json"
    )
    assert artifact["contracts"]["preprocessor_sha256"] == sha256(
        config_dir / "preprocessor_v1.json"
    )
    assert artifact["training"]["rows"] == 4_463_587
    assert artifact["training"]["fraud"] == 3_643
    assert artifact["training"]["fit_intercept"] is False
    assert artifact["threshold_selection"]["source"] == "validation_only"
    assert artifact["threshold_selection"]["test_access"] == "after_threshold_locked"
    assert artifact["metrics"]["validation"][
        "average_precision_pr_auc"
    ] == pytest.approx(0.06403504953017122)
    assert artifact["metrics"]["test"][
        "average_precision_pr_auc"
    ] == pytest.approx(0.11049042402150218)
    assert artifact["metrics"]["stress"]["fraud"] == 296
    assert "accuracy" not in json.dumps(artifact).lower()

    preprocessor = StreamingPreprocessor.load_json(config_dir / "preprocessor_v1.json")
    scorer = PortableLogisticScorer.load_artifact_json(
        artifact_path,
        expected_feature_names=preprocessor.feature_names_out(),
        expected_preprocessor_sha256=sha256(config_dir / "preprocessor_v1.json"),
        expected_temporal_split_sha256=sha256(
            config_dir / "temporal_split_v1.json"
        ),
    )
    assert scorer.threshold == pytest.approx(
        artifact["threshold_selection"]["value"]
    )
    with pytest.raises(ValueError, match="preprocessor_sha256"):
        PortableLogisticScorer.load_artifact_json(
            artifact_path, expected_preprocessor_sha256="00" * 32
        )
