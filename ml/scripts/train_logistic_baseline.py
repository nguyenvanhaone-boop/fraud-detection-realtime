"""Train and evaluate the leakage-safe ML-03 Logistic Regression baseline."""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import platform
import sys
import time
import warnings
from pathlib import Path
from typing import Mapping

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from scipy.linalg import LinAlgWarning
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ML_SRC = PROJECT_ROOT / "ml" / "src"
if str(ML_SRC) not in sys.path:
    sys.path.insert(0, str(ML_SRC))

from fraud_ml import (  # noqa: E402
    LOGISTIC_BASELINE_VERSION,
    PREPROCESSOR_VERSION,
    STRESS_SPLIT,
    TEST_SPLIT,
    TRAIN_SPLIT,
    VALIDATION_SPLIT,
    PortableLogisticScorer,
    StreamingPreprocessor,
    TemporalSplitPlan,
    balanced_class_weights,
    classification_metrics,
    load_split_matrix,
    metrics_at_top_rate,
    select_threshold_for_target_recall,
)
from fraud_ml import tracking  # noqa: E402


DEFAULT_DATA_PATH = (
    PROJECT_ROOT / "data" / "raw" / "PS_20174392719_1491204439457_log.csv"
)
DEFAULT_MANIFEST_PATH = PROJECT_ROOT / "ml" / "config" / "temporal_split_v1.json"
DEFAULT_PREPROCESSOR_PATH = PROJECT_ROOT / "ml" / "config" / "preprocessor_v1.json"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "config" / "logistic_baseline_v1.json"
DEFAULT_REPORT_PATH = PROJECT_ROOT / "ml" / "reports" / "ml03_logistic_baseline.md"
DEFAULT_PR_FIGURE_PATH = (
    PROJECT_ROOT / "ml" / "reports" / "figures" / "07_logistic_pr_curve.png"
)
DEFAULT_COEFFICIENT_FIGURE_PATH = (
    PROJECT_ROOT / "ml" / "reports" / "figures" / "08_logistic_coefficients.png"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train the PaySim Logistic Regression baseline."
    )
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--preprocessor", type=Path, default=DEFAULT_PREPROCESSOR_PATH)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT_PATH)
    parser.add_argument("--pr-figure", type=Path, default=DEFAULT_PR_FIGURE_PATH)
    parser.add_argument(
        "--coefficient-figure", type=Path, default=DEFAULT_COEFFICIENT_FIGURE_PATH
    )
    parser.add_argument("--chunk-size", type=int, default=250_000)
    parser.add_argument("--c", type=float, default=1.0)
    parser.add_argument("--max-iter", type=int, default=100)
    parser.add_argument("--tol", type=float, default=1e-5)
    parser.add_argument("--target-recall", type=float, default=0.80)
    parser.add_argument("--top-rate", type=float, default=0.005)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def load_json_object(path: Path, *, label: str) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{label} JSON root must be an object")
    return payload


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return str(resolved)


def validate_contracts(
    *,
    data_path: Path,
    manifest_path: Path,
    preprocessor_path: Path,
) -> tuple[
    dict[str, object], TemporalSplitPlan, StreamingPreprocessor, str, str, str
]:
    for path, label in (
        (data_path, "PaySim CSV"),
        (manifest_path, "temporal split manifest"),
        (preprocessor_path, "preprocessor"),
    ):
        if not path.is_file():
            raise FileNotFoundError(f"Không tìm thấy {label}: {path}")

    manifest = load_json_object(manifest_path, label="manifest")
    if manifest.get("version") != "paysim-temporal-split-v1":
        raise ValueError("unsupported temporal split manifest version")
    dataset = manifest.get("dataset")
    plan_payload = manifest.get("plan")
    split_stats = manifest.get("splits")
    policy = manifest.get("policy")
    if not all(
        isinstance(value, Mapping)
        for value in (dataset, plan_payload, split_stats, policy)
    ):
        raise ValueError("temporal split manifest is missing contract sections")
    assert isinstance(dataset, Mapping)
    assert isinstance(plan_payload, Mapping)
    assert isinstance(split_stats, Mapping)
    assert isinstance(policy, Mapping)
    if policy.get("threshold_selection") != "validation_only":
        raise ValueError("manifest must require validation-only threshold selection")
    if policy.get("stress_use") != "artifact_stress_test_only":
        raise ValueError("manifest stress policy does not match ML-03")

    plan = TemporalSplitPlan.from_dict(plan_payload)
    preprocessor = StreamingPreprocessor.load_json(preprocessor_path)
    train_stats = split_stats.get(TRAIN_SPLIT)
    if not isinstance(train_stats, Mapping):
        raise ValueError("manifest is missing train statistics")
    if preprocessor.fitted_row_count != int(train_stats["rows"]):
        raise ValueError("preprocessor was not fitted on manifest train rows")

    dataset_hash = file_sha256(data_path)
    expected_hash = str(dataset.get("sha256", "")).upper()
    if dataset_hash != expected_hash:
        raise ValueError("PaySim SHA-256 differs from temporal split manifest")
    if data_path.name != dataset.get("file"):
        raise ValueError("PaySim filename differs from temporal split manifest")
    return (
        manifest,
        plan,
        preprocessor,
        dataset_hash,
        file_sha256(manifest_path),
        file_sha256(preprocessor_path),
    )


def manifest_split_stats(
    manifest: Mapping[str, object], split_name: str
) -> Mapping[str, object]:
    splits = manifest["splits"]
    if not isinstance(splits, Mapping) or not isinstance(
        splits.get(split_name), Mapping
    ):
        raise ValueError(f"manifest is missing {split_name} statistics")
    return splits[split_name]


def assert_split_counts(
    *,
    split_name: str,
    labels: np.ndarray,
    expected: Mapping[str, object],
) -> None:
    if labels.size != int(expected["rows"]) or int(labels.sum()) != int(
        expected["fraud"]
    ):
        raise RuntimeError(f"{split_name} labels differ from manifest")


def train_estimator(
    features: np.ndarray,
    labels: np.ndarray,
    *,
    class_weights: dict[int, float],
    c_value: float,
    max_iter: int,
    tolerance: float,
    seed: int,
) -> LogisticRegression:
    if c_value <= 0 or max_iter <= 0 or tolerance <= 0:
        raise ValueError("C, max-iter and tol must be positive")
    estimator = LogisticRegression(
        solver="newton-cholesky",
        l1_ratio=0.0,
        C=c_value,
        class_weight=class_weights,
        fit_intercept=False,
        max_iter=max_iter,
        tol=tolerance,
        random_state=seed,
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        warnings.simplefilter("error", LinAlgWarning)
        estimator.fit(features, labels)
    if estimator.classes_.tolist() != [0, 1] or estimator.coef_.shape != (
        1,
        features.shape[1],
    ):
        raise RuntimeError("unexpected fitted Logistic Regression shape")
    return estimator


def scorer_from_estimator(
    estimator: LogisticRegression,
    *,
    feature_names: tuple[str, ...],
    threshold: float,
) -> PortableLogisticScorer:
    return PortableLogisticScorer.from_components(
        feature_names=feature_names,
        coefficients=estimator.coef_[0],
        intercept=float(estimator.intercept_[0]),
        threshold=threshold,
    )


def assert_portable_parity(
    estimator: LogisticRegression,
    scorer: PortableLogisticScorer,
    features: np.ndarray,
) -> None:
    expected = estimator.predict_proba(features)[:, 1]
    actual = scorer.predict_score(features)
    # sklearn keeps the float32 input path while the portable scorer promotes
    # coefficients to float64, so sub-micro score differences are expected.
    if not np.allclose(actual, expected, rtol=1e-6, atol=1e-7):
        maximum_error = float(np.max(np.abs(actual - expected)))
        raise RuntimeError(
            f"portable scorer differs from sklearn; max error={maximum_error}"
        )


def build_pr_figure(
    *,
    validation_labels: np.ndarray,
    validation_scores: np.ndarray,
    test_labels: np.ndarray,
    test_scores: np.ndarray,
    threshold: float,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure, axis = plt.subplots(figsize=(8.2, 5.4))
    for name, labels, scores, color in (
        ("Validation", validation_labels, validation_scores, "#2563eb"),
        ("Test", test_labels, test_scores, "#dc2626"),
    ):
        precision, recall, _ = precision_recall_curve(
            labels, scores, drop_intermediate=True
        )
        axis.plot(recall, precision, label=name, color=color, linewidth=1.8)
    threshold_prediction = validation_scores >= threshold
    threshold_recall = validation_labels[threshold_prediction].sum() / max(
        1, validation_labels.sum()
    )
    threshold_precision = validation_labels[threshold_prediction].sum() / max(
        1, threshold_prediction.sum()
    )
    axis.scatter(
        [threshold_recall],
        [threshold_precision],
        color="#111827",
        s=42,
        zorder=3,
        label="Ngưỡng chọn trên validation",
    )
    axis.set(
        xlabel="Recall",
        ylabel="Precision",
        title="Logistic Regression — Precision–Recall theo temporal split",
        xlim=(0, 1),
        ylim=(0, 1),
    )
    axis.grid(alpha=0.25)
    axis.legend(loc="upper right")
    figure.tight_layout()
    figure.savefig(output_path, dpi=160)
    plt.close(figure)


def build_coefficient_figure(
    scorer: PortableLogisticScorer, *, output_path: Path
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    coefficients = np.asarray(scorer.coefficients)
    order = np.argsort(coefficients)
    names = np.asarray(scorer.feature_names)[order]
    values = coefficients[order]
    colors = np.where(values >= 0, "#dc2626", "#2563eb")
    figure, axis = plt.subplots(figsize=(8.4, 5.6))
    axis.barh(names, values, color=colors)
    axis.axvline(0, color="#111827", linewidth=0.8)
    axis.set(
        xlabel="Hệ số mô hình",
        title="Logistic Regression — Hệ số mô hình baseline",
    )
    axis.grid(axis="x", alpha=0.2)
    figure.tight_layout()
    figure.savefig(output_path, dpi=160)
    plt.close(figure)


def percent(value: object) -> str:
    return f"{100 * float(value):.4f}%"


def metric_table(metrics: Mapping[str, object]) -> str:
    matrix = metrics["confusion_matrix"]
    assert isinstance(matrix, Mapping)
    return "\n".join(
        [
            "| Metric | Giá trị |",
            "|---|---:|",
            f"| Số dòng | {int(metrics['rows']):,} |",
            f"| Số fraud | {int(metrics['fraud']):,} |",
            f"| Prevalence | {percent(metrics['prevalence'])} |",
            f"| PR-AUC (Average Precision) | {float(metrics['average_precision_pr_auc']):.6f} |",
            f"| AP lift so với prevalence | {float(metrics['ap_lift_over_prevalence']):.2f}× |",
            f"| ROC-AUC (phụ) | {float(metrics['roc_auc']):.6f} |",
            f"| Precision | {percent(metrics['precision'])} |",
            f"| Recall | {percent(metrics['recall'])} |",
            f"| F1 | {float(metrics['f1']):.6f} |",
            f"| Alert rate | {percent(metrics['alert_rate'])} |",
            f"| Amount-weighted recall | {percent(metrics['amount_weighted_recall'])} |",
            f"| TN / FP / FN / TP | {matrix['true_negative']:,} / {matrix['false_positive']:,} / {matrix['false_negative']:,} / {matrix['true_positive']:,} |",
        ]
    )


def build_report(
    *,
    artifact: Mapping[str, object],
    model_path: Path,
    report_path: Path,
    pr_figure_path: Path,
    coefficient_figure_path: Path,
) -> str:
    training = artifact["training"]
    contracts = artifact["contracts"]
    threshold = artifact["threshold_selection"]
    metrics = artifact["metrics"]
    model = artifact["model"]
    assert all(
        isinstance(value, Mapping)
        for value in (training, contracts, threshold, metrics, model)
    )
    validation = metrics[VALIDATION_SPLIT]
    test = metrics[TEST_SPLIT]
    validation_top = metrics[f"{VALIDATION_SPLIT}_top_rate"]
    test_top = metrics[f"{TEST_SPLIT}_top_rate"]
    stress = metrics[STRESS_SPLIT]
    assert all(
        isinstance(value, Mapping)
        for value in (validation, test, validation_top, test_top, stress)
    )
    split_ranges = contracts["split_ranges"]
    if not isinstance(split_ranges, Mapping):
        raise ValueError("artifact is missing split ranges")

    def step_range(name: str) -> str:
        value = split_ranges[name]
        if not isinstance(value, Mapping):
            raise ValueError(f"artifact contains invalid {name} range")
        return f"{value['start']}–{value['end']}"

    def figure_link(path: Path) -> str:
        try:
            return Path(
                os.path.relpath(path.resolve(), start=report_path.resolve().parent)
            ).as_posix()
        except ValueError:
            return str(path.resolve())

    coefficient_rows = sorted(
        zip(model["feature_names"], model["coefficients"]),
        key=lambda item: abs(float(item[1])),
        reverse=True,
    )
    coefficient_table = "\n".join(
        [
            "| Feature | Hệ số |",
            "|---|---:|",
            *(f"| `{name}` | {float(value):.6f} |" for name, value in coefficient_rows),
        ]
    )
    return f"""# ML-03 — Logistic Regression Baseline

Trạng thái: hoàn thành tự động bằng `ml/scripts/train_logistic_baseline.py`.

## 1. Contract và cấu hình

- Dataset: `{artifact['dataset']['file']}` — SHA-256 `{artifact['dataset']['sha256']}`.
- Split: train {step_range(TRAIN_SPLIT)}, validation {step_range(VALIDATION_SPLIT)}, test {step_range(TEST_SPLIT)}; stress {step_range(STRESS_SPLIT)} chỉ dùng kiểm thử cực đoan.
- Feature: 10 feature stateless từ preprocessor v1; không dùng label, rule flag, raw ID hay balance hậu giao dịch.
- Estimator: scikit-learn `LogisticRegression`, solver `{training['solver']}`, L2 (`l1_ratio=0`), `C={training['c']}`, class weight chỉ tính từ train.
- `fit_intercept=False` vì 5 cột one-hot loại giao dịch đã phủ toàn bộ category; cách này loại quan hệ tuyến tính dư thừa giữa intercept và tổng các cột one-hot.
- Train: {training['rows']:,} dòng / {training['fraud']:,} fraud; hội tụ sau {training['iterations']} iteration.
- Runtime: Python {artifact['environment']['python']}, scikit-learn {artifact['environment']['scikit_learn']}.
- Artifact portable: `{display_path(model_path)}`.

Model dùng class weight nên output được gọi là **model score**, chưa phải xác suất fraud đã calibration. Risk score 0–100 và ngưỡng web cuối cùng thuộc ML-05.

## 2. Chọn ngưỡng không nhìn test

- Nguồn chọn: **validation only**.
- Mục tiêu recall tối thiểu: {percent(threshold['target_recall'])}.
- Ngưỡng model score: `{float(threshold['value']):.10f}`.
- Precision/recall tại điểm chọn trên validation: {percent(threshold['validation_precision'])} / {percent(threshold['validation_recall'])}.
- Sau khi khóa ngưỡng, giá trị này được áp dụng nguyên trạng cho test; stress không tham gia chọn ngưỡng.

## 3. Kết quả validation

{metric_table(validation)}

Tại ngân sách review top {percent(validation_top['requested_top_rate'])}: precision {percent(validation_top['precision'])}, recall {percent(validation_top['recall'])}.

## 4. Kết quả test

{metric_table(test)}

Tại ngân sách review top {percent(test_top['requested_top_rate'])}: precision {percent(test_top['precision'])}, recall {percent(test_top['recall'])}.

## 5. Stress slice

- {stress['rows']:,}/{stress['fraud']:,} giao dịch là fraud do artifact cuối PaySim.
- Score min / mean / median / max: {stress['score_min']:.6f} / {stress['score_mean']:.6f} / {stress['score_median']:.6f} / {stress['score_max']:.6f}.
- Tỷ lệ vượt ngưỡng validation: {percent(stress['alert_rate'])}.
- Không báo PR-AUC/ROC-AUC cho slice một lớp này.

## 6. Hệ số mô hình

{coefficient_table}

![Precision–Recall]({figure_link(pr_figure_path)})

![Hệ số Logistic Regression]({figure_link(coefficient_figure_path)})

## 7. Kết luận và giới hạn

- Baseline dùng đúng temporal split và cùng contract sẽ được dùng để so sánh LightGBM ở ML-04.
- Ngưỡng recall 80% chưa phù hợp vận hành: validation phải cảnh báo {percent(validation['alert_rate'])} giao dịch nhưng precision chỉ {percent(validation['precision'])}. Không dùng baseline này làm ngưỡng web.
- Ngay cả tại ngân sách review top {percent(validation_top['requested_top_rate'])}, precision validation mới đạt {percent(validation_top['precision'])}; ML-04 cần cải thiện rõ rệt khả năng xếp hạng.
- Stateless feature chưa mô tả lịch sử hành vi tài khoản; đây là giới hạn có chủ đích của baseline.
- PaySim là dữ liệu mô phỏng, nên điểm số không đại diện hiệu quả bank-grade.
- Test chỉ được đánh giá sau khi model và ngưỡng đã khóa bằng train/validation.

## Chạy lại

```powershell
.\\.venv\\Scripts\\python.exe ml\\scripts\\train_logistic_baseline.py
```
"""


def run(args: argparse.Namespace) -> None:
    if args.chunk_size <= 0:
        raise ValueError("chunk-size phải lớn hơn 0")
    if not 0.0 < args.target_recall <= 1.0:
        raise ValueError("target-recall phải trong (0, 1]")
    if not 0.0 < args.top_rate <= 1.0:
        raise ValueError("top-rate phải trong (0, 1]")

    data_path = args.data.resolve()
    manifest_path = args.manifest.resolve()
    preprocessor_path = args.preprocessor.resolve()
    (
        manifest,
        plan,
        preprocessor,
        dataset_hash,
        manifest_hash,
        preprocessor_hash,
    ) = validate_contracts(
        data_path=data_path,
        manifest_path=manifest_path,
        preprocessor_path=preprocessor_path,
    )
    train_stats = manifest_split_stats(manifest, TRAIN_SPLIT)
    validation_stats = manifest_split_stats(manifest, VALIDATION_SPLIT)
    test_stats = manifest_split_stats(manifest, TEST_SPLIT)
    stress_stats = manifest_split_stats(manifest, STRESS_SPLIT)

    started = time.perf_counter()
    train = load_split_matrix(
        data_path,
        split_name=TRAIN_SPLIT,
        plan=plan,
        preprocessor=preprocessor,
        expected_rows=int(train_stats["rows"]),
        chunk_size=args.chunk_size,
    )
    assert_split_counts(split_name=TRAIN_SPLIT, labels=train.labels, expected=train_stats)
    class_weights = balanced_class_weights(len(train.labels), int(train.labels.sum()))
    estimator = train_estimator(
        train.features,
        train.labels,
        class_weights=class_weights,
        c_value=args.c,
        max_iter=args.max_iter,
        tolerance=args.tol,
        seed=args.seed,
    )
    feature_names = preprocessor.feature_names_out()
    provisional_scorer = scorer_from_estimator(
        estimator, feature_names=feature_names, threshold=0.5
    )
    parity_sample = train.features[: min(10_000, len(train.labels))]
    assert_portable_parity(estimator, provisional_scorer, parity_sample)
    del train
    gc.collect()

    validation = load_split_matrix(
        data_path,
        split_name=VALIDATION_SPLIT,
        plan=plan,
        preprocessor=preprocessor,
        expected_rows=int(validation_stats["rows"]),
        chunk_size=args.chunk_size,
    )
    assert_split_counts(
        split_name=VALIDATION_SPLIT,
        labels=validation.labels,
        expected=validation_stats,
    )
    validation_scores = provisional_scorer.predict_score(validation.features)
    threshold_selection = select_threshold_for_target_recall(
        validation.labels,
        validation_scores,
        target_recall=args.target_recall,
    )
    scorer = scorer_from_estimator(
        estimator,
        feature_names=feature_names,
        threshold=float(threshold_selection["value"]),
    )
    assert_portable_parity(estimator, scorer, validation.features[:10_000])
    validation_metrics = classification_metrics(
        validation.labels,
        validation_scores,
        threshold=scorer.threshold,
        amounts=validation.amounts,
    )
    validation_top = metrics_at_top_rate(
        validation.labels, validation_scores, top_rate=args.top_rate
    )

    test = load_split_matrix(
        data_path,
        split_name=TEST_SPLIT,
        plan=plan,
        preprocessor=preprocessor,
        expected_rows=int(test_stats["rows"]),
        chunk_size=args.chunk_size,
    )
    assert_split_counts(split_name=TEST_SPLIT, labels=test.labels, expected=test_stats)
    test_scores = scorer.predict_score(test.features)
    test_metrics = classification_metrics(
        test.labels,
        test_scores,
        threshold=scorer.threshold,
        amounts=test.amounts,
    )
    test_top = metrics_at_top_rate(test.labels, test_scores, top_rate=args.top_rate)

    stress = load_split_matrix(
        data_path,
        split_name=STRESS_SPLIT,
        plan=plan,
        preprocessor=preprocessor,
        expected_rows=int(stress_stats["rows"]),
        chunk_size=args.chunk_size,
    )
    assert_split_counts(
        split_name=STRESS_SPLIT, labels=stress.labels, expected=stress_stats
    )
    stress_scores = scorer.predict_score(stress.features)
    stress_metrics: dict[str, object] = {
        "rows": int(stress.labels.size),
        "fraud": int(stress.labels.sum()),
        "score_min": float(stress_scores.min()),
        "score_mean": float(stress_scores.mean()),
        "score_median": float(np.median(stress_scores)),
        "score_max": float(stress_scores.max()),
        "alert_rate": float((stress_scores >= scorer.threshold).mean()),
        "use": "artifact_stress_test_only",
    }

    artifact: dict[str, object] = {
        "version": LOGISTIC_BASELINE_VERSION,
        "dataset": {
            "file": data_path.name,
            "sha256": dataset_hash,
        },
        "contracts": {
            "temporal_split_version": manifest["version"],
            "temporal_split_sha256": manifest_hash,
            "preprocessor_version": PREPROCESSOR_VERSION,
            "preprocessor_sha256": preprocessor_hash,
            "split_ranges": plan.to_dict()["ranges"],
        },
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
        },
        "training": {
            "estimator": "sklearn.linear_model.LogisticRegression",
            "solver": "newton-cholesky",
            "regularization": "l2",
            "l1_ratio": 0.0,
            "c": float(args.c),
            "class_weight_source": "train_only_balanced",
            "class_weights": {str(key): value for key, value in class_weights.items()},
            "fit_intercept": False,
            "rows": int(train_stats["rows"]),
            "fraud": int(train_stats["fraud"]),
            "max_iter": int(args.max_iter),
            "tol": float(args.tol),
            "iterations": int(estimator.n_iter_[0]),
            "seed": int(args.seed),
            "converged": True,
        },
        "threshold_selection": {
            **threshold_selection,
            "source": "validation_only",
            "test_access": "after_threshold_locked",
        },
        "model": scorer.to_dict(),
        "metrics": {
            VALIDATION_SPLIT: validation_metrics,
            f"{VALIDATION_SPLIT}_top_rate": validation_top,
            TEST_SPLIT: test_metrics,
            f"{TEST_SPLIT}_top_rate": test_top,
            STRESS_SPLIT: stress_metrics,
        },
    }

    write_json(args.model, artifact)
    build_pr_figure(
        validation_labels=validation.labels,
        validation_scores=validation_scores,
        test_labels=test.labels,
        test_scores=test_scores,
        threshold=scorer.threshold,
        output_path=args.pr_figure,
    )
    build_coefficient_figure(scorer, output_path=args.coefficient_figure)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        build_report(
            artifact=artifact,
            model_path=args.model,
            report_path=args.report,
            pr_figure_path=args.pr_figure,
            coefficient_figure_path=args.coefficient_figure,
        ),
        encoding="utf-8",
    )

    tracking_failed = False
    if tracking.tracking_enabled():
        try:
            tracked = tracking.log_logistic_baseline(
                artifact,
                files=[args.model, args.report, args.pr_figure, args.coefficient_figure],
                project_root=PROJECT_ROOT,
                source="train_logistic_baseline.py",
            )
            print(tracking.describe(tracked))
        except tracking.TrackingError as error:
            print(f"{error}; local artifacts were written", file=sys.stderr)
            tracking_failed = True

    elapsed = time.perf_counter() - started
    print(f"ML-03 model: {args.model}")
    print(f"ML-03 report: {args.report}")
    print(
        "validation: "
        f"AP={validation_metrics['average_precision_pr_auc']:.6f}; "
        f"precision={validation_metrics['precision']:.4f}; "
        f"recall={validation_metrics['recall']:.4f}"
    )
    print(
        "test: "
        f"AP={test_metrics['average_precision_pr_auc']:.6f}; "
        f"precision={test_metrics['precision']:.4f}; "
        f"recall={test_metrics['recall']:.4f}"
    )
    print(f"elapsed_seconds={elapsed:.2f}")
    if tracking_failed:
        raise SystemExit(3)


if __name__ == "__main__":
    run(parse_args())
