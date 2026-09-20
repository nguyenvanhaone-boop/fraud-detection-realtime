"""Streaming train-only preprocessing for stateless PaySim features."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping

import numpy as np
import pandas as pd

from .features import NUMERIC_FEATURE_COLUMNS, build_stateless_features
from .schema import PAYSIM_TRANSACTION_TYPES


PREPROCESSOR_VERSION = "paysim-stateless-v1"


class PreprocessorNotFittedError(RuntimeError):
    """Raised when transform is called before fitting is finalized."""


class StreamingPreprocessor:
    """Learn numeric scaling and type categories from train chunks only."""

    def __init__(self) -> None:
        width = len(NUMERIC_FEATURE_COLUMNS)
        self._count = 0
        self._mean = np.zeros(width, dtype=np.float64)
        self._m2 = np.zeros(width, dtype=np.float64)
        self._categories: set[str] = set()
        self._scale: np.ndarray | None = None

    @property
    def is_fitted(self) -> bool:
        return self._scale is not None

    @property
    def fitted_row_count(self) -> int:
        return self._count

    @property
    def numeric_mean(self) -> np.ndarray:
        self._require_fitted()
        return self._mean.copy()

    @property
    def numeric_scale(self) -> np.ndarray:
        self._require_fitted()
        assert self._scale is not None
        return self._scale.copy()

    @property
    def type_categories(self) -> tuple[str, ...]:
        self._require_fitted()
        return tuple(sorted(self._categories))

    def _require_fitted(self) -> None:
        if not self.is_fitted:
            raise PreprocessorNotFittedError("preprocessor has not been finalized")

    def partial_fit(self, raw_frame: pd.DataFrame) -> "StreamingPreprocessor":
        if self.is_fitted:
            raise RuntimeError("cannot partial_fit after finalize")
        features = build_stateless_features(raw_frame)
        numeric = features.loc[:, list(NUMERIC_FEATURE_COLUMNS)].to_numpy(
            dtype=np.float64
        )
        if numeric.shape[0] == 0:
            return self

        batch_count = numeric.shape[0]
        batch_mean = numeric.mean(axis=0)
        centered = numeric - batch_mean
        batch_m2 = np.square(centered).sum(axis=0)

        if self._count == 0:
            self._mean = batch_mean
            self._m2 = batch_m2
            self._count = batch_count
        else:
            combined_count = self._count + batch_count
            delta = batch_mean - self._mean
            self._mean = self._mean + delta * batch_count / combined_count
            self._m2 = (
                self._m2
                + batch_m2
                + np.square(delta) * self._count * batch_count / combined_count
            )
            self._count = combined_count

        self._categories.update(features["type"].astype(str).unique())
        return self

    def finalize(self) -> "StreamingPreprocessor":
        if self._count == 0:
            raise ValueError("cannot finalize a preprocessor fitted on zero rows")
        if not self._categories:
            raise ValueError("cannot finalize without transaction type categories")
        variance = np.maximum(self._m2 / self._count, 0.0)
        scale = np.sqrt(variance)
        scale[scale == 0] = 1.0
        self._scale = scale
        return self

    def transform(self, raw_frame: pd.DataFrame) -> np.ndarray:
        self._require_fitted()
        features = build_stateless_features(raw_frame)
        numeric = features.loc[:, list(NUMERIC_FEATURE_COLUMNS)].to_numpy(
            dtype=np.float64
        )
        assert self._scale is not None
        scaled_numeric = (numeric - self._mean) / self._scale

        categories = self.type_categories
        observed = features["type"].astype(str)
        unknown = sorted(set(observed.unique()) - set(categories))
        if unknown:
            raise ValueError(f"transaction types unseen during training: {unknown}")
        one_hot = np.column_stack(
            [observed.eq(category).to_numpy(dtype=np.float64) for category in categories]
        )
        return np.concatenate((scaled_numeric, one_hot), axis=1).astype(
            np.float32, copy=False
        )

    def feature_names_out(self) -> tuple[str, ...]:
        self._require_fitted()
        return (
            *NUMERIC_FEATURE_COLUMNS,
            *(f"type_{category}" for category in self.type_categories),
        )

    def to_dict(self) -> dict[str, object]:
        self._require_fitted()
        assert self._scale is not None
        return {
            "version": PREPROCESSOR_VERSION,
            "fitted_on": "train_only",
            "fitted_row_count": self._count,
            "numeric_features": list(NUMERIC_FEATURE_COLUMNS),
            "numeric_mean": self._mean.tolist(),
            "numeric_scale": self._scale.tolist(),
            "type_categories": list(self.type_categories),
            "output_features": list(self.feature_names_out()),
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> "StreamingPreprocessor":
        if payload.get("version") != PREPROCESSOR_VERSION:
            raise ValueError("unsupported preprocessor version")
        if payload.get("fitted_on") != "train_only":
            raise ValueError("preprocessor artifact must be fitted on train only")

        required_keys = {
            "fitted_row_count",
            "numeric_features",
            "numeric_mean",
            "numeric_scale",
            "type_categories",
            "output_features",
        }
        missing = sorted(required_keys - set(payload))
        if missing:
            raise ValueError(f"preprocessor artifact is missing fields: {missing}")

        numeric_features = tuple(str(value) for value in payload["numeric_features"])
        if numeric_features != NUMERIC_FEATURE_COLUMNS:
            raise ValueError("numeric feature contract does not match this code version")

        raw_categories = payload["type_categories"]
        if not isinstance(raw_categories, (list, tuple)):
            raise ValueError("type categories must be an ordered list")
        categories = tuple(str(value) for value in raw_categories)
        if (
            not categories
            or len(set(categories)) != len(categories)
            or categories != tuple(sorted(categories))
            or not set(categories).issubset(PAYSIM_TRANSACTION_TYPES)
        ):
            raise ValueError("invalid transaction type category contract")

        expected_output = (
            *NUMERIC_FEATURE_COLUMNS,
            *(f"type_{category}" for category in categories),
        )
        output_features = tuple(str(value) for value in payload["output_features"])
        if output_features != expected_output:
            raise ValueError("output feature contract does not match artifact state")

        count_value = payload["fitted_row_count"]
        if (
            isinstance(count_value, bool)
            or not isinstance(count_value, int)
            or count_value <= 0
        ):
            raise ValueError("invalid fitted row count")

        instance = cls()
        instance._count = count_value
        try:
            instance._mean = np.asarray(payload["numeric_mean"], dtype=np.float64)
            instance._scale = np.asarray(payload["numeric_scale"], dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise ValueError("numeric preprocessor state must be numeric") from exc
        instance._categories = set(categories)
        if instance._mean.shape != (len(NUMERIC_FEATURE_COLUMNS),):
            raise ValueError("invalid numeric mean shape")
        if instance._scale.shape != (len(NUMERIC_FEATURE_COLUMNS),):
            raise ValueError("invalid numeric scale shape")
        if not np.isfinite(instance._mean).all() or not np.isfinite(instance._scale).all():
            raise ValueError("numeric preprocessor state must be finite")
        if (instance._scale <= 0).any():
            raise ValueError("invalid fitted preprocessor state")
        return instance

    def save_json(self, path: str | Path) -> None:
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    @classmethod
    def load_json(cls, path: str | Path) -> "StreamingPreprocessor":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(payload, Mapping):
            raise TypeError("preprocessor JSON root must be an object")
        return cls.from_dict(payload)
