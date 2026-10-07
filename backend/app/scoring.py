import hashlib
import json
import os
from pathlib import Path

import pandas as pd

from fraud_ml.baseline import LOGISTIC_BASELINE_VERSION, PortableLogisticScorer
from fraud_ml.preprocessing import StreamingPreprocessor
from fraud_ml.reasons import linear_reason_codes, risk_score

from .schemas import TransactionIn
from .policy import DemoPolicy


class ScoringService:
    def __init__(self, config_dir: Path):
        self.policy = DemoPolicy()
        requested_model = os.environ.get("SCORING_MODEL", "baseline").strip().lower()
        if requested_model not in {"baseline", "lightgbm"}:
            raise ValueError("SCORING_MODEL must be baseline or lightgbm")
        self.mode = requested_model
        preprocessor_path = config_dir / "preprocessor_v1.json"
        split_path = config_dir / "temporal_split_v1.json"
        model_path = config_dir / "logistic_baseline_v1.json"
        self.preprocessor = StreamingPreprocessor.load_json(preprocessor_path)
        if requested_model == "lightgbm":
            artifact_dir = Path(os.environ.get("ML_ARTIFACT_DIR", str(config_dir.parent / "artifacts")))
            artifact_path = artifact_dir / "lightgbm_v1.json"
            native_model_path = artifact_dir / "lightgbm_v1.txt"
            if not artifact_path.is_file() or not native_model_path.is_file():
                raise ValueError(
                    "SCORING_MODEL=lightgbm requires lightgbm_v1.json and "
                    "lightgbm_v1.txt in ML_ARTIFACT_DIR"
                )
            try:
                from fraud_ml.lightgbm_scoring import LightGBMScorer
                self.lightgbm = LightGBMScorer(
                    artifact_path, native_model_path, preprocessor_path, split_path
                )
            except ModuleNotFoundError as exc:
                if exc.name != "lightgbm":
                    raise
                raise ValueError(
                    "SCORING_MODEL=lightgbm requires the optional lightgbm package"
                ) from exc
            self.artifact = self.lightgbm.artifact
            self.model_hash = self.lightgbm.model_hash
            self.metrics()  # Reject incomplete evaluation metadata before accepting traffic.
            return
        self.artifact = json.loads(model_path.read_text())
        self.scorer = PortableLogisticScorer.load_artifact_json(
            model_path,
            expected_feature_names=self.preprocessor.feature_names_out(),
            expected_preprocessor_sha256=hashlib.sha256(preprocessor_path.read_bytes()).hexdigest(),
            expected_temporal_split_sha256=hashlib.sha256(split_path.read_bytes()).hexdigest(),
        )
        self.model_hash = hashlib.sha256(model_path.read_bytes()).hexdigest()

    def metrics(self) -> dict:
        metrics = self.artifact["metrics"]
        validation = metrics["validation"]
        test = metrics["test"]
        threshold = self.artifact["threshold_selection"]
        return {
            "model_version": self.artifact.get("version", LOGISTIC_BASELINE_VERSION),
            "model_sha256": self.model_hash,
            "model_type": self.artifact.get("model", {}).get(
                "model_type", self.artifact.get("training", {}).get("model_type", "unknown")
            ),
            "score_semantics": "uncalibrated_ranking_score",
            "threshold": threshold["value"],
            "threshold_source": threshold["source"],
            "target_recall": threshold["target_recall"],
            "validation": {
                "rows": validation["rows"], "fraud": validation["fraud"],
                "pr_auc": validation["average_precision_pr_auc"],
                "precision": validation["precision"], "recall": validation["recall"],
                "f1": validation["f1"], "alert_rate": validation["alert_rate"],
                "confusion_matrix": validation["confusion_matrix"],
            },
            "test": {
                "rows": test["rows"], "fraud": test["fraud"],
                "pr_auc": test["average_precision_pr_auc"],
                "precision": test["precision"], "recall": test["recall"],
                "f1": test["f1"], "alert_rate": test["alert_rate"],
                "confusion_matrix": test["confusion_matrix"],
            },
            "latency": {"p95_ms": None, "source": "not measured in artifact"},
            "decision_policy": self.policy.describe(),
        }

    def score(self, transaction: TransactionIn) -> dict:
        if self.mode == "lightgbm":
            result = self.lightgbm.explain(
                step=transaction.step,
                transaction_type=transaction.type,
                amount=format(transaction.amount, ".2f"),
                top_k=3,
            )
            return {
                "model_score": result["model_score"],
                "risk_score": result["risk_score"],
                "reason_codes": result["explanation"]["reason_codes"],
                "model_version": result["model_version"],
                "model_sha256": self.model_hash,
                "scoring_mode": "lightgbm_runtime",
                "score_semantics": result["score_semantics"],
                **self.policy.apply(result["model_score"]),
                "explanation": result["explanation"],
                "explanation_method": "lightgbm_tree_shap",
                "artifact_sha256": result["artifact_sha256"],
            }
        frame = pd.DataFrame([{
            "step": transaction.step,
            "type": transaction.type,
            "amount": float(transaction.amount),
        }])
        matrix = self.preprocessor.transform(frame)
        score = float(self.scorer.predict_score(matrix)[0])
        reason_codes = linear_reason_codes(
            self.scorer.feature_names,
            matrix[0],
            self.scorer.coefficients,
            top_k=3,
        )
        return {
            "model_score": score,
            "risk_score": risk_score(score),
            "reason_codes": reason_codes,
            "model_version": LOGISTIC_BASELINE_VERSION,
            "model_sha256": self.model_hash,
            "scoring_mode": "baseline_demo",
            "score_semantics": "uncalibrated_ranking_score",
            **self.policy.apply(score),
            "explanation_method": "linear_contribution",
        }
