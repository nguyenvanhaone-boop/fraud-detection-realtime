"""Reusable data utilities for the fraud-detection project."""

from .data import iter_paysim_csv, load_paysim_csv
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
    "NUMERIC_FEATURE_COLUMNS",
    "PAYSIM_COLUMNS",
    "PAYSIM_TRANSACTION_TYPES",
    "PREPROCESSOR_VERSION",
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
    "PreprocessorNotFittedError",
    "StepRange",
    "StreamingPreprocessor",
    "TemporalSplitPlan",
    "UnsafeFeatureError",
    "assign_temporal_split",
    "build_stateless_features",
    "derive_temporal_split_plan",
    "iter_paysim_csv",
    "load_paysim_csv",
    "validate_model_feature_columns",
    "validate_paysim_schema",
]
