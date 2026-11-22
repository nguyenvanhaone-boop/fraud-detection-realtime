"""Optional MLflow experiment tracking and model registry (MLOPS-02, DEC-023).

Tracking is opt-in: every public helper is a no-op unless the
``MLFLOW_TRACKING_URI`` environment variable is set, and ``mlflow`` is only
imported after that check. Training scripts and the API therefore behave
exactly as before on machines without MLflow.

Only metrics that already exist in the locked training artifacts are logged
(PR-AUC, precision, recall, F1, alert rate, confusion matrix, ...). Accuracy is
never logged because it is not a project metric (AGENTS.md).
"""

from __future__ import annotations

import hashlib
import math
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, MutableMapping, Sequence

TRACKING_URI_ENV = "MLFLOW_TRACKING_URI"
EXPERIMENT_ENV = "MLFLOW_EXPERIMENT_NAME"
DEFAULT_EXPERIMENT = "fraudshield-paysim"
LIGHTGBM_REGISTERED_MODEL = "lightgbm_v1"
INSTALL_HINT = "pip install -r ml/requirements-mlflow.txt"
IMPORT_SOURCE = "log_mlflow_runs.py"

_CONFUSION_SHORT = {
    "true_negative": "tn",
    "false_positive": "fp",
    "false_negative": "fn",
    "true_positive": "tp",
}
_PARAM_VALUE_LIMIT = 500


class TrackingError(RuntimeError):
    """MLflow was requested through the environment but logging failed."""


@dataclass(frozen=True)
class TrackedRun:
    run_id: str
    experiment_id: str
    registered_model: str | None = None
    model_version: str | None = None


def tracking_uri(environ: Mapping[str, str] | None = None) -> str | None:
    value = (environ if environ is not None else os.environ).get(TRACKING_URI_ENV, "")
    value = value.strip()
    return value or None


def tracking_enabled(environ: Mapping[str, str] | None = None) -> bool:
    return tracking_uri(environ) is not None


def experiment_name(environ: Mapping[str, str] | None = None) -> str:
    value = (environ if environ is not None else os.environ).get(EXPERIMENT_ENV, "")
    return value.strip() or DEFAULT_EXPERIMENT


def run_name_for(base: str, source: str) -> str:
    """``<base>-imported`` for locked-artifact imports, ``<base>-trained`` otherwise."""

    return f"{base}-{'imported' if source == IMPORT_SOURCE else 'trained'}"


def _is_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def flatten_metrics(metrics: Mapping[str, object]) -> dict[str, float]:
    """Flatten ``artifact["metrics"]`` into ``<split>_<metric>`` floats.

    Non-finite values, strings and anything named like accuracy are skipped.
    Confusion matrices become ``<split>_tn/fp/fn/tp``.
    """

    flat: dict[str, float] = {}
    for split, values in metrics.items():
        if not isinstance(values, Mapping):
            continue
        for key, value in values.items():
            if "accuracy" in str(key).lower():
                continue
            if key == "confusion_matrix" and isinstance(value, Mapping):
                for cell, short in _CONFUSION_SHORT.items():
                    if _is_number(value.get(cell)):
                        flat[f"{split}_{short}"] = float(value[cell])
            elif _is_number(value):
                flat[f"{split}_{key}"] = float(value)
    return flat


def flatten_params(values: Mapping[str, object], prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    for key, value in values.items():
        name = f"{prefix}{key}"
        if isinstance(value, Mapping):
            flat.update(flatten_params(value, prefix=f"{name}."))
        else:
            flat[name] = str(value)[:_PARAM_VALUE_LIMIT]
    return flat


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def git_commit(cwd: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


def _import_mlflow() -> Any:
    try:
        import mlflow  # noqa: PLC0415 - optional dependency, imported lazily
    except ImportError as error:  # pragma: no cover - depends on environment
        raise TrackingError(
            f"{TRACKING_URI_ENV} is set but mlflow is not installed; run `{INSTALL_HINT}`"
        ) from error
    return mlflow


def _common_tags(
    artifact: Mapping[str, Any], *, source: str, project_root: Path
) -> dict[str, str]:
    contracts = artifact.get("contracts", {})
    dataset = artifact.get("dataset", {})
    tags: MutableMapping[str, str] = {
        "fraudshield.task": "MLOPS-02",
        "fraudshield.source": source,
        "fraudshield.model_version": str(artifact.get("version", "")),
        "fraudshield.dataset": "PaySim (public synthetic data)",
        "fraudshield.dataset_file": str(dataset.get("file", "")),
        "fraudshield.dataset_sha256": str(dataset.get("sha256", "")),
        "fraudshield.split": "temporal (step-based, no random split)",
        "fraudshield.threshold_source": str(
            artifact.get("threshold_selection", {}).get("source", "")
        ),
        "fraudshield.excluded_features": "isFraud (label only), isFlaggedFraud",
    }
    for key in (
        "temporal_split_version",
        "temporal_split_sha256",
        "preprocessor_version",
        "preprocessor_sha256",
    ):
        if key in contracts:
            tags[f"fraudshield.{key}"] = str(contracts[key])
    commit = git_commit(project_root)
    if commit:
        tags["mlflow.source.git.commit"] = commit
    return dict(tags)


def _training_params(artifact: Mapping[str, Any]) -> dict[str, str]:
    params = flatten_params(artifact.get("training", {}), prefix="training.")
    threshold = artifact.get("threshold_selection", {})
    for key in ("value", "target_recall", "source"):
        if key in threshold:
            params[f"threshold.{key}"] = str(threshold[key])
    params.update(flatten_params(artifact.get("environment", {}), prefix="env."))
    return params


def _start_run(mlflow: Any, run_name: str, environ: Mapping[str, str] | None) -> Any:
    mlflow.set_tracking_uri(tracking_uri(environ))
    mlflow.set_experiment(experiment_name(environ))
    return mlflow.start_run(run_name=run_name)


def _log_files(mlflow: Any, files: Sequence[Path], artifact_path: str) -> None:
    for path in files:
        if path is not None and Path(path).is_file():
            mlflow.log_artifact(str(path), artifact_path=artifact_path)


def log_logistic_baseline(
    artifact: Mapping[str, Any],
    *,
    files: Sequence[Path],
    project_root: Path,
    source: str,
    run_name: str | None = None,
    environ: Mapping[str, str] | None = None,
) -> TrackedRun | None:
    """Log one Logistic Regression run; returns ``None`` when tracking is off."""

    if not tracking_enabled(environ):
        return None
    mlflow = _import_mlflow()
    name = run_name or run_name_for("logistic_baseline_v1", source)
    try:
        with _start_run(mlflow, name, environ) as run:
            mlflow.set_tags(
                {
                    **_common_tags(artifact, source=source, project_root=project_root),
                    "fraudshield.model_family": "logistic_regression",
                }
            )
            mlflow.log_params(_training_params(artifact))
            mlflow.log_metrics(flatten_metrics(artifact.get("metrics", {})))
            _log_files(mlflow, files, "contract")
            return TrackedRun(run.info.run_id, run.info.experiment_id)
    except TrackingError:
        raise
    except Exception as error:  # noqa: BLE001 - surface any client/server failure
        raise TrackingError(f"MLflow logging failed: {error}") from error


def log_lightgbm(
    artifact: Mapping[str, Any],
    *,
    model_path: Path,
    files: Sequence[Path],
    project_root: Path,
    source: str,
    registered_model_name: str | None = LIGHTGBM_REGISTERED_MODEL,
    run_name: str | None = None,
    environ: Mapping[str, str] | None = None,
) -> TrackedRun | None:
    """Log one LightGBM run and optionally register the booster.

    The registered version is tagged with the SHA-256 of the exact model text
    file the API loads, so registry and runtime can be compared byte for byte.
    """

    if not tracking_enabled(environ):
        return None
    model_sha = file_sha256(model_path)
    expected_sha = str(artifact.get("model_sha256", "")).upper()
    if expected_sha and expected_sha != model_sha:
        raise TrackingError("model file SHA-256 differs from LightGBM artifact")
    mlflow = _import_mlflow()
    try:
        import lightgbm as lgb  # noqa: PLC0415

        name = run_name or run_name_for("lightgbm_v1", source)
        with _start_run(mlflow, name, environ) as run:
            mlflow.set_tags(
                {
                    **_common_tags(artifact, source=source, project_root=project_root),
                    "fraudshield.model_family": "lightgbm",
                    "fraudshield.model_sha256": model_sha,
                    "fraudshield.score_semantics": str(
                        artifact.get("score_semantics", "")
                    ),
                }
            )
            mlflow.log_params(_training_params(artifact))
            metrics = flatten_metrics(artifact.get("metrics", {}))
            for key, value in artifact.get("baseline_comparison", {}).items():
                if _is_number(value):
                    metrics[f"baseline_{key}"] = float(value)
            mlflow.log_metrics(metrics)
            _log_files(mlflow, [model_path, *files], "contract")

            version: str | None = None
            if registered_model_name:
                booster = lgb.Booster(model_file=str(model_path))
                info = mlflow.lightgbm.log_model(
                    booster,
                    name="model",
                    registered_model_name=registered_model_name,
                    pip_requirements=[f"lightgbm=={lgb.__version__}"],
                )
                version = str(info.registered_model_version)
                client = mlflow.MlflowClient()
                for key, value in {
                    "model_sha256": model_sha,
                    "model_version": str(artifact.get("version", "")),
                    "score_semantics": str(artifact.get("score_semantics", "")),
                    "threshold_value": str(
                        artifact.get("threshold_selection", {}).get("value", "")
                    ),
                    "source": source,
                }.items():
                    client.set_model_version_tag(
                        registered_model_name, version, key, value
                    )
            return TrackedRun(
                run.info.run_id,
                run.info.experiment_id,
                registered_model_name if version else None,
                version,
            )
    except TrackingError:
        raise
    except Exception as error:  # noqa: BLE001 - surface any client/server failure
        raise TrackingError(f"MLflow logging failed: {error}") from error


def describe(run: TrackedRun | None) -> str:
    if run is None:
        return "MLflow: disabled (MLFLOW_TRACKING_URI not set)"
    text = f"MLflow: run_id={run.run_id}; experiment_id={run.experiment_id}"
    if run.model_version:
        text += f"; registered {run.registered_model} version {run.model_version}"
    return text
