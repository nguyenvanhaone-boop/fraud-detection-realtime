"""Train and evaluate the ML-04 LightGBM model on the locked temporal split."""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import platform
import sys
import time
from pathlib import Path
from typing import Mapping

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from fraud_ml.evaluation import (  # noqa: E402
    classification_metrics,
    metrics_at_top_rate,
    select_threshold_for_target_recall,
)
from fraud_ml.model_data import load_split_matrix  # noqa: E402
from fraud_ml.preprocessing import PREPROCESSOR_VERSION, StreamingPreprocessor  # noqa: E402
from fraud_ml.temporal import (  # noqa: E402
    STRESS_SPLIT,
    TEST_SPLIT,
    TRAIN_SPLIT,
    VALIDATION_SPLIT,
    TemporalSplitPlan,
)
from fraud_ml import tracking  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def load_json(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train ML-04 LightGBM with the locked PaySim temporal split")
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/PS_20174392719_1491204439457_log.csv")
    parser.add_argument("--manifest", type=Path, default=ROOT / "ml/config/temporal_split_v1.json")
    parser.add_argument("--preprocessor", type=Path, default=ROOT / "ml/config/preprocessor_v1.json")
    parser.add_argument("--baseline", type=Path, default=ROOT / "ml/config/logistic_baseline_v1.json")
    parser.add_argument("--artifact", type=Path, default=ROOT / "ml/artifacts/lightgbm_v1.json")
    parser.add_argument("--model", type=Path, default=ROOT / "ml/artifacts/lightgbm_v1.txt")
    parser.add_argument("--report", type=Path, default=ROOT / "ml/reports/ml04_lightgbm.md")
    parser.add_argument("--chunk-size", type=int, default=250_000)
    parser.add_argument("--num-boost-round", type=int, default=300)
    parser.add_argument("--early-stopping-rounds", type=int, default=40)
    parser.add_argument("--learning-rate", type=float, default=0.05)
    parser.add_argument("--num-leaves", type=int, default=7)
    parser.add_argument("--min-data-in-leaf", type=int, default=100)
    parser.add_argument("--top-rate", type=float, default=0.005)
    parser.add_argument("--target-recall", type=float, default=0.80)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--num-threads", type=int, default=4)
    parser.add_argument("--scale-pos-weight", type=float, default=1.0,
                        help="positive class weight; default 1 lets tree splits model the rare class directly")
    parser.add_argument("--mlflow-register-name", default=tracking.LIGHTGBM_REGISTERED_MODEL,
                        help="MLflow registered model name; empty string skips registration. "
                             "Only used when MLFLOW_TRACKING_URI is set")
    return parser.parse_args(argv)


def validate_inputs(args: argparse.Namespace) -> tuple[dict[str, object], TemporalSplitPlan, StreamingPreprocessor, dict[str, object]]:
    for path in (args.data, args.manifest, args.preprocessor, args.baseline):
        if not path.is_file():
            raise FileNotFoundError(path)
    manifest = load_json(args.manifest)
    if manifest.get("version") != "paysim-temporal-split-v1":
        raise ValueError("unsupported temporal split manifest")
    if manifest.get("policy", {}).get("threshold_selection") != "validation_only" or manifest.get("policy", {}).get("stress_use") != "artifact_stress_test_only":
        raise ValueError("manifest must require validation-only selection and isolated stress")
    if manifest.get("dataset", {}).get("sha256", "").upper() != sha256(args.data):
        raise ValueError("PaySim SHA-256 differs from temporal split manifest")
    if args.data.name != manifest["dataset"]["file"]:
        raise ValueError("PaySim filename differs from temporal split manifest")
    plan = TemporalSplitPlan.from_dict(manifest["plan"])
    preprocessor = StreamingPreprocessor.load_json(args.preprocessor)
    if preprocessor.fitted_row_count != int(manifest["splits"][TRAIN_SPLIT]["rows"]):
        raise ValueError("preprocessor train row count differs from manifest")
    baseline = load_json(args.baseline)
    if baseline.get("version") != "paysim-logistic-baseline-v1":
        raise ValueError("unsupported Logistic Regression baseline")
    for key, path in (("preprocessor_sha256", args.preprocessor), ("temporal_split_sha256", args.manifest)):
        if baseline.get("contracts", {}).get(key, "").upper() != sha256(path):
            raise ValueError(f"baseline comparison contract mismatch: {key}")
    if baseline.get("dataset", {}).get("sha256", "").upper() != manifest["dataset"]["sha256"].upper():
        raise ValueError("baseline comparison dataset mismatch")
    for name in (VALIDATION_SPLIT, TEST_SPLIT):
        ap = baseline["metrics"][name]["average_precision_pr_auc"]
        if not np.isfinite(ap) or not 0 < ap <= 1:
            raise ValueError("invalid baseline average precision")
    return manifest, plan, preprocessor, baseline


def load_split(args, manifest, plan, preprocessor, name: str):
    stats = manifest["splits"][name]
    matrix = load_split_matrix(
        args.data,
        split_name=name,
        plan=plan,
        preprocessor=preprocessor,
        expected_rows=int(stats["rows"]),
        chunk_size=args.chunk_size,
    )
    if matrix.labels.size != int(stats["rows"]) or int(matrix.labels.sum()) != int(stats["fraud"]):
        raise ValueError(f"{name} labels differ from manifest")
    return matrix


def main(argv=None) -> int:
    args = parse_args(argv)
    if min(args.num_boost_round, args.early_stopping_rounds, args.min_data_in_leaf, args.num_threads, args.chunk_size) <= 0 or args.num_leaves < 2:
        raise ValueError("boosting and tree settings must be positive")
    if not 0.0 < args.learning_rate <= 1.0:
        raise ValueError("learning rate must be within (0, 1]")
    if not 0 < args.target_recall <= 1 or not 0 < args.top_rate <= 1:
        raise ValueError("target recall and top rate must be within (0, 1]")
    if not np.isfinite(args.scale_pos_weight) or args.scale_pos_weight <= 0:
        raise ValueError("scale-pos-weight must be finite and positive")
    inputs = {path.resolve() for path in (args.data, args.manifest, args.preprocessor, args.baseline)}
    outputs = [path.resolve() for path in (args.model, args.artifact, args.report)]
    if len(set(outputs)) != 3 or inputs.intersection(outputs):
        raise ValueError("output paths must be distinct from each other and inputs")
    started = time.perf_counter()
    manifest, plan, preprocessor, baseline = validate_inputs(args)
    train = load_split(args, manifest, plan, preprocessor, TRAIN_SPLIT)
    validation = load_split(args, manifest, plan, preprocessor, VALIDATION_SPLIT)
    if np.unique(train.labels).size != 2 or np.unique(validation.labels).size != 2:
        raise ValueError("training and validation require both classes")
    scale_pos_weight = float(args.scale_pos_weight)

    model = lgb.LGBMClassifier(
        objective="binary",
        metric="average_precision",
        n_estimators=args.num_boost_round,
        learning_rate=args.learning_rate,
        num_leaves=args.num_leaves,
        min_child_samples=args.min_data_in_leaf,
        max_depth=-1,
        reg_lambda=1.0,
        scale_pos_weight=scale_pos_weight,
        random_state=args.seed,
        n_jobs=args.num_threads,
        verbosity=-1,
        deterministic=True,
        force_col_wise=True,
    )
    model.fit(
        train.features,
        train.labels,
        eval_X=validation.features,
        eval_y=validation.labels,
        eval_metric="average_precision",
        callbacks=[lgb.early_stopping(args.early_stopping_rounds, first_metric_only=True, verbose=False)],
    )
    del train
    gc.collect()
    validation_scores = model.predict_proba(validation.features, num_iteration=model.best_iteration_)[:, 1]
    threshold = select_threshold_for_target_recall(validation.labels, validation_scores, target_recall=args.target_recall)
    validation_metrics = classification_metrics(validation.labels, validation_scores, threshold=threshold["value"], amounts=validation.amounts)
    validation_top = metrics_at_top_rate(validation.labels, validation_scores, top_rate=args.top_rate)
    del validation
    gc.collect()

    test = load_split(args, manifest, plan, preprocessor, TEST_SPLIT)
    test_scores = model.predict_proba(test.features, num_iteration=model.best_iteration_)[:, 1]
    test_metrics = classification_metrics(test.labels, test_scores, threshold=threshold["value"], amounts=test.amounts)
    test_top = metrics_at_top_rate(test.labels, test_scores, top_rate=args.top_rate)
    del test
    gc.collect()
    stress = load_split(args, manifest, plan, preprocessor, STRESS_SPLIT)
    stress_scores = model.predict_proba(stress.features, num_iteration=model.best_iteration_)[:, 1]
    stress_metrics = {
        "rows": int(stress.labels.size), "fraud": int(stress.labels.sum()),
        "score_min": float(stress_scores.min()), "score_mean": float(stress_scores.mean()),
        "score_median": float(np.median(stress_scores)), "score_max": float(stress_scores.max()),
        "alert_rate": float((stress_scores >= threshold["value"]).mean()),
        "use": "artifact_stress_test_only",
    }

    args.model.parent.mkdir(parents=True, exist_ok=True)
    model.booster_.save_model(str(args.model), num_iteration=model.best_iteration_)
    restored = lgb.Booster(model_file=str(args.model))
    np.testing.assert_allclose(restored.predict(stress.features), stress_scores, rtol=1e-12, atol=1e-12)
    artifact = {
        "version": "paysim-lightgbm-v1",
        "dataset": {"file": args.data.name, "sha256": sha256(args.data)},
        "contracts": {
            "temporal_split_version": manifest["version"], "temporal_split_sha256": sha256(args.manifest),
            "preprocessor_version": PREPROCESSOR_VERSION, "preprocessor_sha256": sha256(args.preprocessor),
            "split_ranges": plan.to_dict()["ranges"],
        },
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "lightgbm": lgb.__version__},
        "training": {
            "model_type": "lightgbm.LGBMClassifier", "objective": "binary", "seed": args.seed,
            "num_threads": args.num_threads, "requested_boost_rounds": args.num_boost_round,
            "best_iteration": int(model.best_iteration_), "early_stopping_rounds": args.early_stopping_rounds,
            "learning_rate": args.learning_rate, "num_leaves": args.num_leaves,
            "min_data_in_leaf": args.min_data_in_leaf, "scale_pos_weight": scale_pos_weight,
            "early_stopping_metric": "average_precision", "reg_lambda": 1.0,
            "deterministic": True, "force_col_wise": True,
            "class_weight_source": "explicit_candidate_selected_on_validation",
            "train_rows": int(manifest["splits"][TRAIN_SPLIT]["rows"]), "train_fraud": int(manifest["splits"][TRAIN_SPLIT]["fraud"]),
        },
        "model_file": args.model.name,
        "model_sha256": sha256(args.model),
        "score_semantics": "uncalibrated_ranking_score",
        "feature_names": list(preprocessor.feature_names_out()),
        "threshold_selection": {**threshold, "source": "validation_only", "test_access": "after_threshold_locked"},
        "baseline_comparison": {
            "model_version": baseline["version"],
            "validation_pr_auc": baseline["metrics"][VALIDATION_SPLIT]["average_precision_pr_auc"],
            "test_pr_auc": baseline["metrics"][TEST_SPLIT]["average_precision_pr_auc"],
            "validation_pr_auc_lift": validation_metrics["average_precision_pr_auc"] / baseline["metrics"][VALIDATION_SPLIT]["average_precision_pr_auc"],
            "test_pr_auc_lift": test_metrics["average_precision_pr_auc"] / baseline["metrics"][TEST_SPLIT]["average_precision_pr_auc"],
        },
        "metrics": {VALIDATION_SPLIT: validation_metrics, f"{VALIDATION_SPLIT}_top_rate": validation_top, TEST_SPLIT: test_metrics, f"{TEST_SPLIT}_top_rate": test_top, STRESS_SPLIT: stress_metrics},
    }
    args.artifact.parent.mkdir(parents=True, exist_ok=True)
    args.artifact.write_text(json.dumps(artifact, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(build_report(artifact), encoding="utf-8", newline="\n")
    exit_code = 0
    if tracking.tracking_enabled():
        try:
            tracked = tracking.log_lightgbm(
                artifact, model_path=args.model, files=[args.artifact, args.report],
                project_root=ROOT, source="train_lightgbm.py",
                registered_model_name=args.mlflow_register_name or None,
            )
            print(tracking.describe(tracked))
        except tracking.TrackingError as error:
            print(f"{error}; local artifacts were written", file=sys.stderr)
            exit_code = 3
    print(f"ML-04 model: {args.model}")
    print(f"ML-04 artifact: {args.artifact}")
    print(f"validation: AP={validation_metrics['average_precision_pr_auc']:.6f}; precision={validation_metrics['precision']:.4f}; recall={validation_metrics['recall']:.4f}")
    print(f"test: AP={test_metrics['average_precision_pr_auc']:.6f}; precision={test_metrics['precision']:.4f}; recall={test_metrics['recall']:.4f}")
    print(f"best_iteration={model.best_iteration_}; elapsed_seconds={time.perf_counter() - started:.2f}")
    return exit_code


def build_report(artifact: Mapping[str, object]) -> str:
    training = artifact["training"]
    metrics = artifact["metrics"]
    threshold = artifact["threshold_selection"]
    comparison = artifact["baseline_comparison"]
    validation = metrics[VALIDATION_SPLIT]
    test = metrics[TEST_SPLIT]
    validation_top = metrics[f"{VALIDATION_SPLIT}_top_rate"]
    test_top = metrics[f"{TEST_SPLIT}_top_rate"]
    return f"""# ML-04 LightGBM model v1

LightGBM uses the locked PaySim temporal split and the existing train-fitted
stateless preprocessor. `isFraud` is the label only. `isFlaggedFraud`, balances
and account IDs are excluded from features; stress is never used for selection.

## Training

- Best iteration: `{training['best_iteration']}` of `{training['requested_boost_rounds']}`.
- Learning rate: `{training['learning_rate']}`; leaves: `{training['num_leaves']}`;
  minimum data per leaf: `{training['min_data_in_leaf']}`.
- Positive class weight: `{training['scale_pos_weight']:.6f}`, selected on validation.
- Early stopping uses average precision only; validation prevalence is unchanged.
- Threshold: `{threshold['value']:.10f}`, selected on validation only for recall
  floor `{threshold['target_recall']:.2%}`.
- Compared with Logistic Regression baseline, PR-AUC lift is
  `{comparison['validation_pr_auc_lift']:.2f}x` on validation and
  `{comparison['test_pr_auc_lift']:.2f}x` on test.

## Results

| Split | PR-AUC | Precision | Recall | F1 | Alert rate |
|---|---:|---:|---:|---:|---:|
| Validation | {validation['average_precision_pr_auc']:.6f} | {validation['precision']:.4%} | {validation['recall']:.4%} | {validation['f1']:.6f} | {validation['alert_rate']:.4%} |
| Test | {test['average_precision_pr_auc']:.6f} | {test['precision']:.4%} | {test['recall']:.4%} | {test['f1']:.6f} | {test['alert_rate']:.4%} |

At the fixed top-{validation_top['requested_top_rate']:.2%} review budget, validation
precision/recall are `{validation_top['precision']:.4%}` / `{validation_top['recall']:.4%}`;
test precision/recall are `{test_top['precision']:.4%}` / `{test_top['recall']:.4%}`.
The output is an uncalibrated ranking score, not a fraud probability. The model
artifact is local and ignored by Git because it is generated from PaySim.

Confusion matrix (TN, FP, FN, TP):

- Validation: {validation['confusion_matrix']}.
- Test: {test['confusion_matrix']}.

## Reproduction and limitations

Run `.venv/bin/python ml/scripts/train_lightgbm.py` after installing
`ml/requirements.txt` and restoring the hash-verified PaySim CSV. Model SHA-256:
`{artifact['model_sha256']}`. The report is a point estimate without confidence
intervals. See `ml04_experiments.md` for validation search and test-access history.
The 80% recall threshold is offline only: review volume remains high. Deployment,
calibration and operational thresholds remain ML-05/owner review tasks.
"""


if __name__ == "__main__":
    raise SystemExit(main())
