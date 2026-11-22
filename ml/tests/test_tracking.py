"""MLOPS-02: MLflow tracking is opt-in and never changes the default pipeline."""

import json
import sys
import types
from pathlib import Path

import pytest

ML_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_ROOT / "src"))
sys.path.insert(0, str(ML_ROOT / "scripts"))

from fraud_ml import tracking  # noqa: E402
from test_lightgbm import experiment  # noqa: E402,F401 - reuse small fixture

import log_mlflow_runs  # noqa: E402
import train_lightgbm as trainer  # noqa: E402


class FakeRun:
    def __init__(self, calls):
        self.calls = calls
        self.info = types.SimpleNamespace(run_id="run-1", experiment_id="7")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.calls.append(("end_run",))
        return False


def fake_mlflow(calls):
    module = types.ModuleType("mlflow")
    module.set_tracking_uri = lambda uri: calls.append(("uri", uri))
    module.set_experiment = lambda name: calls.append(("experiment", name))
    module.start_run = lambda run_name: (calls.append(("run", run_name)), FakeRun(calls))[1]
    module.set_tags = lambda tags: calls.append(("tags", dict(tags)))
    module.log_params = lambda params: calls.append(("params", dict(params)))
    module.log_metrics = lambda metrics: calls.append(("metrics", dict(metrics)))
    module.log_artifact = lambda path, artifact_path=None: calls.append(("artifact", Path(path).name))

    def log_model(model, name, registered_model_name, pip_requirements):
        calls.append(("log_model", name, registered_model_name, model.num_trees() > 0))
        return types.SimpleNamespace(registered_model_version=3)

    module.lightgbm = types.SimpleNamespace(log_model=log_model)

    class Client:
        def set_model_version_tag(self, name, version, key, value):
            calls.append(("version_tag", name, version, key, value))

    module.MlflowClient = Client
    return module


def by_kind(calls, kind):
    return [call for call in calls if call[0] == kind]


def test_tracking_is_disabled_without_uri(monkeypatch):
    monkeypatch.delenv(tracking.TRACKING_URI_ENV, raising=False)
    monkeypatch.setitem(sys.modules, "mlflow", None)  # any import would fail
    assert not tracking.tracking_enabled()
    assert tracking.tracking_enabled({tracking.TRACKING_URI_ENV: "  "}) is False
    assert tracking.log_logistic_baseline({}, files=[], project_root=ML_ROOT, source="t") is None
    assert tracking.describe(None).startswith("MLflow: disabled")


def test_flatten_metrics_keeps_project_metrics_and_drops_accuracy():
    flat = tracking.flatten_metrics({
        "test": {"average_precision_pr_auc": .2, "precision": .1, "recall": .8, "f1": .17,
                 "accuracy": .99, "balanced_accuracy": .9, "roc_auc": None,
                 "confusion_matrix": {"true_negative": 5, "false_positive": 1,
                                      "false_negative": 2, "true_positive": 3}},
        "stress": {"score_max": float("nan"), "use": "artifact_stress_test_only", "rows": 4},
        "note": "ignored",
    })
    assert flat == {"test_average_precision_pr_auc": .2, "test_precision": .1,
                    "test_recall": .8, "test_f1": .17, "test_tn": 5.0, "test_fp": 1.0,
                    "test_fn": 2.0, "test_tp": 3.0, "stress_rows": 4.0}


def test_lightgbm_training_without_uri_is_unchanged(experiment, monkeypatch, capsys):  # noqa: F811
    monkeypatch.delenv(tracking.TRACKING_URI_ENV, raising=False)
    monkeypatch.setitem(sys.modules, "mlflow", None)
    assert trainer.main(experiment[0]) == 0
    assert "MLflow" not in capsys.readouterr().out


def test_lightgbm_training_logs_run_and_registers_model(experiment, monkeypatch, capsys):  # noqa: F811
    calls = []
    monkeypatch.setenv(tracking.TRACKING_URI_ENV, "http://mlflow.test:5000")
    monkeypatch.delenv(tracking.EXPERIMENT_ENV, raising=False)
    monkeypatch.setitem(sys.modules, "mlflow", fake_mlflow(calls))
    argv, _ = experiment
    assert trainer.main(argv) == 0
    args = trainer.parse_args(argv)
    artifact = json.loads(args.artifact.read_text())

    assert ("uri", "http://mlflow.test:5000") in calls
    assert ("experiment", tracking.DEFAULT_EXPERIMENT) in calls
    assert by_kind(calls, "run") == [("run", "lightgbm_v1-trained")]
    tags = by_kind(calls, "tags")[0][1]
    assert tags["fraudshield.model_sha256"] == artifact["model_sha256"]
    assert tags["fraudshield.source"] == "train_lightgbm.py"
    assert tags["fraudshield.dataset_sha256"] == artifact["dataset"]["sha256"]
    metrics = by_kind(calls, "metrics")[0][1]
    assert metrics["test_average_precision_pr_auc"] == artifact["metrics"]["test"]["average_precision_pr_auc"]
    assert {"validation_f1", "test_tp", "baseline_test_pr_auc_lift"} <= metrics.keys()
    assert not [key for key in metrics if "accuracy" in key]
    params = by_kind(calls, "params")[0][1]
    assert params["threshold.source"] == "validation_only"
    assert params["training.best_iteration"] == str(artifact["training"]["best_iteration"])
    assert {name for _, name in by_kind(calls, "artifact")} == {"model.txt", "result.json", "report.md"}
    assert by_kind(calls, "log_model") == [("log_model", "model", "lightgbm_v1", True)]
    assert ("version_tag", "lightgbm_v1", "3", "model_sha256", artifact["model_sha256"]) in calls
    assert "registered lightgbm_v1 version 3" in capsys.readouterr().out


def test_lightgbm_registration_can_be_skipped(experiment, monkeypatch):  # noqa: F811
    calls = []
    monkeypatch.setenv(tracking.TRACKING_URI_ENV, "http://mlflow.test:5000")
    monkeypatch.setitem(sys.modules, "mlflow", fake_mlflow(calls))
    assert trainer.main(experiment[0] + ["--mlflow-register-name", ""]) == 0
    assert by_kind(calls, "log_model") == []
    assert by_kind(calls, "metrics")


def test_tracking_failure_keeps_local_outputs_and_exits_nonzero(experiment, monkeypatch):  # noqa: F811
    module = fake_mlflow([])

    def broken(name):
        raise ConnectionError("server down")

    module.set_experiment = broken
    monkeypatch.setenv(tracking.TRACKING_URI_ENV, "http://mlflow.test:5000")
    monkeypatch.setitem(sys.modules, "mlflow", module)
    argv, _ = experiment
    assert trainer.main(argv) == 3
    args = trainer.parse_args(argv)
    assert args.model.is_file() and args.artifact.is_file()


def test_backfill_rejects_model_that_differs_from_artifact(experiment, monkeypatch, capsys):  # noqa: F811
    argv, _ = experiment
    monkeypatch.delenv(tracking.TRACKING_URI_ENV, raising=False)
    assert trainer.main(argv) == 0
    args = trainer.parse_args(argv)
    calls = []
    monkeypatch.setenv(tracking.TRACKING_URI_ENV, "http://mlflow.test:5000")
    monkeypatch.setitem(sys.modules, "mlflow", fake_mlflow(calls))
    args.model.write_text(args.model.read_text() + "\n")
    code = log_mlflow_runs.main(["--skip-baseline", "--lightgbm-artifact", str(args.artifact),
                                 "--lightgbm-model", str(args.model)])
    assert code == 1
    assert "SHA-256" in capsys.readouterr().err
    assert by_kind(calls, "run") == []


def test_run_name_suffix_follows_source():
    assert tracking.run_name_for("lightgbm_v1", tracking.IMPORT_SOURCE) == "lightgbm_v1-imported"
    assert tracking.run_name_for("lightgbm_v1", "train_lightgbm.py") == "lightgbm_v1-trained"
    assert tracking.run_name_for("logistic_baseline_v1", "train_logistic_baseline.py") == (
        "logistic_baseline_v1-trained")


def test_backfill_logs_imported_runs(experiment, monkeypatch, tmp_path):  # noqa: F811
    argv, _ = experiment
    monkeypatch.delenv(tracking.TRACKING_URI_ENV, raising=False)
    assert trainer.main(argv) == 0
    args = trainer.parse_args(argv)
    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps({"version": "paysim-logistic-baseline-v1",
                                    "metrics": {"test": {"f1": .1}}}))
    calls = []
    monkeypatch.setenv(tracking.TRACKING_URI_ENV, "http://mlflow.test:5000")
    monkeypatch.setitem(sys.modules, "mlflow", fake_mlflow(calls))
    code = log_mlflow_runs.main(["--baseline", str(baseline),
                                 "--baseline-report", str(tmp_path / "missing.md"),
                                 "--lightgbm-artifact", str(args.artifact),
                                 "--lightgbm-model", str(args.model),
                                 "--lightgbm-report", str(args.report)])
    assert code == 0
    assert by_kind(calls, "run") == [("run", "logistic_baseline_v1-imported"),
                                     ("run", "lightgbm_v1-imported")]
    assert {tags["fraudshield.source"] for _, tags in by_kind(calls, "tags")} == {
        tracking.IMPORT_SOURCE}


def test_backfill_requires_tracking_uri(monkeypatch):
    monkeypatch.delenv(tracking.TRACKING_URI_ENV, raising=False)
    assert log_mlflow_runs.main([]) == 2
