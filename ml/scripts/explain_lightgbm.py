"""Explain one transaction with local ML-04 artifacts, without network access."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml/src"))

from fraud_ml.lightgbm_scoring import LightGBMScorer  # noqa: E402


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--step", required=True, type=int)
    cli.add_argument("--type", dest="transaction_type", required=True)
    cli.add_argument("--amount", required=True)
    cli.add_argument("--top-k", default=3, type=int)
    cli.add_argument("--artifact", type=Path, default=ROOT / "ml/artifacts/lightgbm_v1.json")
    cli.add_argument("--model", type=Path, default=ROOT / "ml/artifacts/lightgbm_v1.txt")
    cli.add_argument("--preprocessor", type=Path, default=ROOT / "ml/config/preprocessor_v1.json")
    cli.add_argument("--manifest", type=Path, default=ROOT / "ml/config/temporal_split_v1.json")
    args = cli.parse_args(argv)
    try:
        scorer = LightGBMScorer(args.artifact, args.model, args.preprocessor, args.manifest)
        result = scorer.explain(step=args.step, transaction_type=args.transaction_type,
                                amount=args.amount, top_k=args.top_k)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Explanation failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
