"""Log the locked ML-03/ML-04 artifacts to MLflow without retraining (MLOPS-02).

Use this on a machine that already has the hash-verified artifacts the API
serves. The LightGBM text file is checked against ``model_sha256`` before it is
registered, so the registry version is byte-identical to the deployed model.

    MLFLOW_TRACKING_URI=http://127.0.0.1:5050 \\
        .venv/bin/python ml/scripts/log_mlflow_runs.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from fraud_ml import tracking  # noqa: E402


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--baseline", type=Path, default=ROOT / "ml/config/logistic_baseline_v1.json")
    parser.add_argument("--baseline-report", type=Path, default=ROOT / "ml/reports/ml03_logistic_baseline.md")
    parser.add_argument("--lightgbm-artifact", type=Path, default=ROOT / "ml/artifacts/lightgbm_v1.json")
    parser.add_argument("--lightgbm-model", type=Path, default=ROOT / "ml/artifacts/lightgbm_v1.txt")
    parser.add_argument("--lightgbm-report", type=Path, default=ROOT / "ml/reports/ml04_lightgbm.md")
    parser.add_argument("--register-name", default=tracking.LIGHTGBM_REGISTERED_MODEL,
                        help="registered model name; empty string skips registration")
    parser.add_argument("--skip-baseline", action="store_true")
    parser.add_argument("--skip-lightgbm", action="store_true")
    return parser.parse_args(argv)


def load_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def main(argv=None) -> int:
    args = parse_args(argv)
    if not tracking.tracking_enabled():
        print(f"{tracking.TRACKING_URI_ENV} is not set; nothing to log.", file=sys.stderr)
        return 2
    try:
        if not args.skip_baseline:
            baseline = load_json(args.baseline)
            if baseline.get("version") != "paysim-logistic-baseline-v1":
                raise ValueError("unsupported Logistic Regression artifact")
            run = tracking.log_logistic_baseline(
                baseline, files=[args.baseline, args.baseline_report],
                project_root=ROOT, source=tracking.IMPORT_SOURCE,
            )
            print(f"logistic_baseline_v1 -> {tracking.describe(run)}")
        if not args.skip_lightgbm:
            artifact = load_json(args.lightgbm_artifact)
            if artifact.get("version") != "paysim-lightgbm-v1":
                raise ValueError("unsupported LightGBM artifact")
            run = tracking.log_lightgbm(
                artifact, model_path=args.lightgbm_model,
                files=[args.lightgbm_artifact, args.lightgbm_report],
                project_root=ROOT, source=tracking.IMPORT_SOURCE,
                registered_model_name=args.register_name or None,
            )
            print(f"lightgbm_v1 -> {tracking.describe(run)}")
    except (OSError, ValueError, tracking.TrackingError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
