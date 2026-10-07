"""Reusable data utilities for the fraud-detection project."""

from .baseline import (
    LOGISTIC_BASELINE_VERSION,
    PortableLogisticScorer,
    balanced_class_weights,
)
from .data import iter_paysim_csv, load_paysim_csv
from .evaluation import (
    classification_metrics,
    metrics_at_top_rate,
    select_threshold_for_target_recall,
)
from .reasons import RiskPolicyError, classify_score, linear_reason_codes, risk_score
from .features import (
    NUMERIC_FEATURE_COLUMNS,
    SAFE_RAW_FEATURE_COLUMNS,
    STATELESS_FEATURE_COLUMNS,
    FeatureValidationError,
    build_stateless_features,
)
from .preprocessing import (
    PREPROCESSOR_VERSION,
    PreprocessorNotFittedError,
    StreamingPreprocessor,
)
from .model_data import MODEL_READ_COLUMNS, SplitMatrix, load_split_matrix
from .schema import (
    MODEL_EXCLUDED_COLUMNS,
    PAYSIM_COLUMNS,
    PAYSIM_TRANSACTION_TYPES,
    STRICT_REALTIME_FEATURE_COLUMNS,
    PaySimSchemaError,
    UnsafeFeatureError,
    validate_model_feature_columns,
    validate_paysim_schema,
)
from .temporal import (
    ALL_SPLITS,
    PRIMARY_SPLITS,
    STRESS_SPLIT,
    TEST_SPLIT,
    TRAIN_SPLIT,
    VALIDATION_SPLIT,
    StepRange,
    TemporalSplitPlan,
    assign_temporal_split,
    derive_temporal_split_plan,
)

__all__ = [
    "MODEL_EXCLUDED_COLUMNS",
    "MODEL_READ_COLUMNS",
    "NUMERIC_FEATURE_COLUMNS",
    "PAYSIM_COLUMNS",
    "PAYSIM_TRANSACTION_TYPES",
    "PREPROCESSOR_VERSION",
    "LOGISTIC_BASELINE_VERSION",
    "PRIMARY_SPLITS",
    "SAFE_RAW_FEATURE_COLUMNS",
    "STATELESS_FEATURE_COLUMNS",
    "STRESS_SPLIT",
    "STRICT_REALTIME_FEATURE_COLUMNS",
    "TEST_SPLIT",
    "TRAIN_SPLIT",
    "VALIDATION_SPLIT",
    "ALL_SPLITS",
    "FeatureValidationError",
    "PaySimSchemaError",
    "PortableLogisticScorer",
    "PreprocessorNotFittedError",
    "StepRange",
    "StreamingPreprocessor",
    "SplitMatrix",
    "TemporalSplitPlan",
    "UnsafeFeatureError",
    "assign_temporal_split",
    "balanced_class_weights",
    "build_stateless_features",
    "classification_metrics",
    "derive_temporal_split_plan",
    "iter_paysim_csv",
    "load_split_matrix",
    "load_paysim_csv",
    "metrics_at_top_rate",
    "select_threshold_for_target_recall",
    "RiskPolicyError",
    "classify_score",
    "linear_reason_codes",
    "risk_score",
    "LightGBMScorer",
    "grouped_contributions",
    "validate_model_feature_columns",
    "validate_paysim_schema",
]


def __getattr__(name):
    """Load the optional LightGBM scorer only when an offline caller needs it."""
    if name in {"LightGBMScorer", "grouped_contributions"}:
        try:
            from .lightgbm_scoring import LightGBMScorer, grouped_contributions
        except ModuleNotFoundError as exc:
            if exc.name != "lightgbm":
                raise
            raise ModuleNotFoundError(
                "LightGBM is required for the offline LightGBM scorer; "
                "the realtime baseline API does not depend on it"
            ) from exc
        globals().update({
            "LightGBMScorer": LightGBMScorer,
            "grouped_contributions": grouped_contributions,
        })
        return globals()[name]
    raise AttributeError(name)
