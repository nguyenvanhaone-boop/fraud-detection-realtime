"""Hash-checked offline LightGBM scoring and additive TreeSHAP explanations."""

from __future__ import annotations

import hashlib
import json
import math
from decimal import Decimal, InvalidOperation
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from .preprocessing import PREPROCESSOR_VERSION, StreamingPreprocessor
from .reasons import risk_score
from .schema import PAYSIM_TRANSACTION_TYPES


def _digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest().upper()


def _object(content: bytes, label: str) -> dict:
    value = json.loads(content)
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def grouped_contributions(names, values) -> list[dict]:
    """Sum signed effects before ranking; one-hot and cyclic terms share groups."""
    groups = {
        "amount": ("amount_log1p",),
        "hour": ("hour_sin", "hour_cos"),
        "weekday": ("weekday_sin", "weekday_cos"),
        "transaction_type": tuple(name for name in names if name.startswith("type_")),
    }
    effects = dict(zip(names, values, strict=True))
    if set(effects) != {name for members in groups.values() for name in members}:
        raise ValueError("unsupported explanation feature contract")
    result = []
    for group, members in groups.items():
        contribution = math.fsum(float(effects[name]) for name in members)
        if not math.isfinite(contribution):
            raise ValueError("non-finite grouped contribution")
        result.append({"group": group, "features": list(members),
                       "contribution": contribution})
    return result


class LightGBMScorer:
    """Load local ML-04 artifacts; this class does not apply a decision policy."""

    def __init__(self, artifact_path: Path, model_path: Path,
                 preprocessor_path: Path, manifest_path: Path):
        artifact_bytes = Path(artifact_path).read_bytes()
        self.artifact = _object(artifact_bytes, "model metadata")
        artifact = self.artifact
        if artifact.get("version") != "paysim-lightgbm-v1":
            raise ValueError("unsupported LightGBM artifact version")
        if artifact.get("score_semantics") != "uncalibrated_ranking_score":
            raise ValueError("unsupported score semantics")
        contracts = artifact.get("contracts")
        if not isinstance(contracts, dict):
            raise ValueError("missing model contracts")
        if contracts.get("preprocessor_version") != PREPROCESSOR_VERSION:
            raise ValueError("unsupported preprocessor version")
        if contracts.get("temporal_split_version") != "paysim-temporal-split-v1":
            raise ValueError("unsupported split version")

        # Parse the exact bytes checked here, avoiding a second read before loading.
        model_bytes = Path(model_path).read_bytes()
        prep_bytes = Path(preprocessor_path).read_bytes()
        split_bytes = Path(manifest_path).read_bytes()
        for label, content, expected in (
            ("model", model_bytes, artifact.get("model_sha256")),
            ("preprocessor", prep_bytes, contracts.get("preprocessor_sha256")),
            ("temporal split", split_bytes, contracts.get("temporal_split_sha256")),
        ):
            if not isinstance(expected, str) or _digest(content) != expected.upper():
                raise ValueError(f"{label} SHA-256 mismatch")
        manifest = _object(split_bytes, "temporal split")
        self.preprocessor = StreamingPreprocessor.from_dict(_object(prep_bytes, "preprocessor"))
        self.feature_names = self.preprocessor.feature_names_out()
        if artifact.get("feature_names") != list(self.feature_names):
            raise ValueError("model feature order differs from preprocessor")
        if artifact.get("dataset") != manifest.get("dataset") and (
            not isinstance(artifact.get("dataset"), dict)
            or any(artifact["dataset"].get(key) != manifest.get("dataset", {}).get(key)
                   for key in ("file", "sha256"))
        ):
            raise ValueError("model dataset differs from split manifest")
        if self.preprocessor.fitted_row_count != manifest["splits"]["train"]["rows"]:
            raise ValueError("preprocessor train count differs from manifest")
        if contracts.get("split_ranges") != manifest["plan"]["ranges"]:
            raise ValueError("model split ranges differ from manifest")
        self.model = lgb.Booster(model_str=model_bytes.decode("utf-8"))
        width = len(self.feature_names)
        if self.model.num_feature() != width or self.model.num_model_per_iteration() != 1:
            raise ValueError("model dimensions differ from binary feature contract")
        objective = self.model.dump_model().get("objective")
        if objective != "binary sigmoid:1":
            raise ValueError("model must use binary objective with sigmoid 1")
        # ML-04 v1 was fitted with NumPy, so native names are positional Column_N.
        if self.model.feature_name() not in (list(self.feature_names), [f"Column_{i}" for i in range(width)]):
            raise ValueError("native model feature order differs from metadata")
        self.model_hash = _digest(model_bytes)
        self.artifact_hash = _digest(artifact_bytes)

    def explain(self, *, step: int, transaction_type: str, amount: str,
                top_k: int = 3) -> dict:
        if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 4:
            raise ValueError("top_k must be an integer from 1 to 4")
        if isinstance(step, bool) or not isinstance(step, int) or not 1 <= step <= 2147483647:
            raise ValueError("step must be a positive 32-bit integer")
        if transaction_type not in PAYSIM_TRANSACTION_TYPES:
            raise ValueError("unknown transaction type")
        try:
            value = Decimal(str(amount))
            if not value.is_finite() or not 0 <= value <= Decimal("99999999999999.99"):
                raise ValueError("amount is out of range")
            if value != value.quantize(Decimal("0.01")):
                raise ValueError("amount must have at most two decimal places")
        except InvalidOperation as exc:
            raise ValueError("amount must be a finite decimal") from exc
        frame = pd.DataFrame([{"step": step, "type": transaction_type, "amount": float(value)}])
        matrix = self.preprocessor.transform(frame)
        score = float(self.model.predict(matrix, num_threads=1)[0])
        raw = float(self.model.predict(matrix, raw_score=True, num_threads=1)[0])
        effects = np.asarray(self.model.predict(matrix, pred_contrib=True, num_threads=1))
        if effects.shape != (1, len(self.feature_names) + 1) or not np.isfinite(effects).all():
            raise ValueError("invalid TreeSHAP contribution output")
        bias = float(effects[0, -1])
        groups = grouped_contributions(self.feature_names, effects[0, :-1])
        reconstructed = math.fsum([bias, *(row["contribution"] for row in groups)])
        if not math.isfinite(raw) or not math.isclose(reconstructed, raw, rel_tol=1e-8, abs_tol=1e-8):
            raise ValueError("TreeSHAP contributions do not reconstruct model raw score")
        sigmoid = 1 / (1 + math.exp(-raw)) if raw >= 0 else math.exp(raw) / (1 + math.exp(raw))
        if not math.isclose(sigmoid, score, rel_tol=1e-8, abs_tol=1e-10):
            raise ValueError("raw score sigmoid differs from model score")
        positive = sorted((row for row in groups if row["contribution"] > 0),
                          key=lambda row: (-row["contribution"], row["group"]))
        return {
            "model_version": self.artifact["version"], "model_sha256": self.model_hash,
            "artifact_sha256": self.artifact_hash, "mode": "offline_explanation",
            "score_semantics": "uncalibrated_ranking_score", "model_score": score,
            "risk_score": risk_score(score), "decision": None, "operational_threshold": None,
            "explanation": {
                "method": "lightgbm_tree_shap", "units": "raw_model_log_odds",
                "raw_score": raw, "base_value": bias, "groups": groups,
                "reconstruction_error": abs(reconstructed - raw),
                "reason_codes": [
                    {"code": f"MODEL_{row['group'].upper()}_INCREASES_SCORE", **row}
                    for row in positive[:top_k]
                ],
            },
        }
