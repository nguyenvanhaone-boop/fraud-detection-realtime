"""Small chronological fixtures exercise training without the local PaySim file."""

import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import pytest

ML_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_ROOT / "src"))
sys.path.insert(0, str(ML_ROOT / "scripts"))

import train_lightgbm as trainer
from check_ml04_ready import check
from fraud_ml.preprocessing import StreamingPreprocessor
from fraud_ml.temporal import StepRange, TemporalSplitPlan


@pytest.fixture
def experiment(tmp_path):
    frame = pd.DataFrame([
        {"step": step, "type": kind, "amount": float(10 + i * 100),
         "isFraud": int(step == 5 or (kind == "TRANSFER" and i >= 15))}
        for step in range(1, 6)
        for kind in ("TRANSFER", "CASH_OUT", "DEBIT", "PAYMENT", "CASH_IN")
        for i in range(20)
    ])
    csv = tmp_path / "sample.csv"
    frame.to_csv(csv, index=False)
    prep = StreamingPreprocessor().partial_fit(frame[frame.step <= 2]).finalize()
    prep_path = tmp_path / "preprocessor_v1.json"
    prep.save_json(prep_path)
    plan = TemporalSplitPlan(StepRange("train", 1, 2), StepRange("validation", 3, 3),
                             StepRange("test", 4, 4), StepRange("stress", 5, 5), (.5, .25, .25))
    stats = {}
    for span in plan.ranges():
        subset = frame[frame.step.between(span.start, span.end)]
        stats[span.name] = {"rows": len(subset), "fraud": int(subset.isFraud.sum())}
    manifest = {
        "version": "paysim-temporal-split-v1", "plan": plan.to_dict(), "splits": stats,
        "dataset": {"file": csv.name, "sha256": trainer.sha256(csv)},
        "policy": {"threshold_selection": "validation_only", "stress_use": "artifact_stress_test_only"},
    }
    manifest_path = tmp_path / "temporal_split_v1.json"
    manifest_path.write_text(json.dumps(manifest))
    baseline_path = tmp_path / "logistic_baseline_v1.json"
    baseline_path.write_text(json.dumps({
        "version": "paysim-logistic-baseline-v1", "dataset": manifest["dataset"],
        "contracts": {"preprocessor_sha256": trainer.sha256(prep_path),
                      "temporal_split_sha256": trainer.sha256(manifest_path)},
        "metrics": {name: {"average_precision_pr_auc": .1} for name in ("validation", "test")},
    }))
    argv = ["--data", str(csv), "--manifest", str(manifest_path),
            "--preprocessor", str(prep_path), "--baseline", str(baseline_path),
            "--artifact", str(tmp_path / "result.json"), "--model", str(tmp_path / "model.txt"),
            "--report", str(tmp_path / "report.md"), "--num-boost-round", "12",
            "--early-stopping-rounds", "3", "--min-data-in-leaf", "2", "--num-threads", "1"]
    return argv, frame


def test_training_locks_threshold_before_test_and_restores_model(experiment, monkeypatch):
    argv, frame = experiment
    args = trainer.parse_args(argv)
    events = []
    original_load = trainer.load_split
    original_select = trainer.select_threshold_for_target_recall

    def load(*args):
        events.append(args[-1])
        return original_load(*args)

    def select(*args, **kwargs):
        events.append("threshold_locked")
        return original_select(*args, **kwargs)

    monkeypatch.setattr(trainer, "load_split", load)
    monkeypatch.setattr(trainer, "select_threshold_for_target_recall", select)
    assert trainer.main(argv) == 0
    assert events == ["train", "validation", "threshold_locked", "test", "stress"]
    artifact = json.loads(args.artifact.read_text())
    assert artifact["model_sha256"] == trainer.sha256(args.model)
    assert artifact["training"]["early_stopping_metric"] == "average_precision"
    assert artifact["metrics"]["stress"]["use"] == "artifact_stress_test_only"
    assert artifact["training"]["train_rows"] == 200
    prep = StreamingPreprocessor.load_json(args.preprocessor)
    model = lgb.Booster(model_file=str(args.model))
    scores = model.predict(prep.transform(frame[frame.step == 4]))
    threshold = artifact["threshold_selection"]["value"]
    metrics = trainer.classification_metrics(frame[frame.step == 4].isFraud.to_numpy(), scores, threshold=threshold)
    assert metrics["confusion_matrix"] == artifact["metrics"]["test"]["confusion_matrix"]
    assert check(args.data, args.manifest.parent) == []


@pytest.mark.parametrize("target", ["data", "manifest", "preprocessor", "baseline"])
def test_changed_inputs_fail_closed(experiment, target):
    args = trainer.parse_args(experiment[0])
    path = getattr(args, target)
    if target == "baseline":
        value = json.loads(path.read_text())
        value["contracts"]["preprocessor_sha256"] = "bad"
        path.write_text(json.dumps(value))
    else:
        path.write_text(path.read_text() + "\n")
    with pytest.raises(ValueError, match="SHA-256|contract mismatch"):
        trainer.validate_inputs(args)
    assert check(args.data, args.manifest.parent)


@pytest.mark.parametrize("flag,value", [("--num-threads", "0"), ("--min-data-in-leaf", "0"),
    ("--scale-pos-weight", "nan"), ("--target-recall", "nan"), ("--top-rate", "0")])
def test_invalid_settings_do_not_start_training(experiment, flag, value):
    with pytest.raises(ValueError):
        trainer.main(experiment[0] + [flag, value])


def test_outputs_cannot_overwrite_inputs(experiment):
    argv, _ = experiment
    args = trainer.parse_args(argv)
    with pytest.raises(ValueError, match="output paths"):
        trainer.main(argv + ["--model", str(args.preprocessor)])
