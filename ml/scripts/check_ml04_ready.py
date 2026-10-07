"""Fail-closed readiness check for the ML-04 LightGBM training run."""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def check(csv_path: Path, config_dir: Path) -> list[str]:
    problems: list[str] = []
    if not csv_path.is_file():
        problems.append(f"PaySim CSV not found: {csv_path}")
    if importlib.util.find_spec("lightgbm") is None:
        problems.append("Python package lightgbm is not installed")
    else:
        try:
            import lightgbm
            if lightgbm.__version__ != "4.7.0":
                problems.append("Install pinned lightgbm==4.7.0 from ml/requirements.txt")
        except (ImportError, OSError) as exc:
            problems.append(f"LightGBM runtime cannot load: {exc}")
    for name in ("temporal_split_v1.json", "preprocessor_v1.json", "logistic_baseline_v1.json"):
        path = config_dir / name
        if not path.is_file():
            problems.append(f"required contract not found: {path}")
    if not problems:
        try:
            from train_lightgbm import parse_args, validate_inputs
            validate_inputs(parse_args([
                "--data", str(csv_path),
                "--manifest", str(config_dir / "temporal_split_v1.json"),
                "--preprocessor", str(config_dir / "preprocessor_v1.json"),
                "--baseline", str(config_dir / "logistic_baseline_v1.json"),
            ]))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            problems.append(f"ML-04 contract validation failed: {exc}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check ML-04 LightGBM prerequisites without training")
    parser.add_argument("--csv", type=Path, default=ROOT / "data/raw/PS_20174392719_1491204439457_log.csv")
    parser.add_argument("--config-dir", type=Path, default=ROOT / "ml/config")
    args = parser.parse_args(argv)
    problems = check(args.csv, args.config_dir)
    if problems:
        for problem in problems:
            print(f"BLOCKED: {problem}", file=sys.stderr)
        return 1
    print("READY: ML-04 prerequisites are present; training is not run by this check.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
