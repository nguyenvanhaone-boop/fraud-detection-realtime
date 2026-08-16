"""Preallocated split matrices for deterministic baseline training/evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .data import iter_paysim_csv
from .features import SAFE_RAW_FEATURE_COLUMNS
from .preprocessing import StreamingPreprocessor
from .temporal import ALL_SPLITS, TemporalSplitPlan, assign_temporal_split


MODEL_READ_COLUMNS = (*SAFE_RAW_FEATURE_COLUMNS, "isFraud")


@dataclass(frozen=True)
class SplitMatrix:
    features: np.ndarray
    labels: np.ndarray
    amounts: np.ndarray

    def __post_init__(self) -> None:
        rows = self.labels.shape[0]
        if self.features.ndim != 2 or self.features.shape[0] != rows:
            raise ValueError("feature matrix row count must match labels")
        if self.labels.ndim != 1 or self.amounts.shape != (rows,):
            raise ValueError("labels and amounts must be one-dimensional")


def load_split_matrix(
    data_path: str | Path,
    *,
    split_name: str,
    plan: TemporalSplitPlan,
    preprocessor: StreamingPreprocessor,
    expected_rows: int,
    chunk_size: int = 250_000,
) -> SplitMatrix:
    """Load exactly one temporal split without concatenating chunk lists."""

    if split_name not in ALL_SPLITS:
        raise ValueError(f"unknown split name: {split_name}")
    if expected_rows <= 0 or chunk_size <= 0:
        raise ValueError("expected rows and chunk size must be positive")

    width = len(preprocessor.feature_names_out())
    features = np.empty((expected_rows, width), dtype=np.float32)
    labels = np.empty(expected_rows, dtype=np.int8)
    amounts = np.empty(expected_rows, dtype=np.float64)
    cursor = 0

    for chunk in iter_paysim_csv(
        data_path,
        columns=MODEL_READ_COLUMNS,
        chunk_size=chunk_size,
    ):
        assigned = assign_temporal_split(chunk["step"], plan)
        selected = chunk.loc[assigned.eq(split_name)]
        if selected.empty:
            continue
        selected_labels = np.asarray(selected["isFraud"], dtype=np.int64)
        if set(np.unique(selected_labels)) - {0, 1}:
            raise ValueError("isFraud must contain only 0 and 1")
        end = cursor + len(selected)
        if end > expected_rows:
            raise ValueError(f"{split_name} contains more rows than its manifest")
        features[cursor:end] = preprocessor.transform(
            selected.loc[:, list(SAFE_RAW_FEATURE_COLUMNS)]
        )
        labels[cursor:end] = selected_labels.astype(np.int8, copy=False)
        amounts[cursor:end] = np.asarray(selected["amount"], dtype=np.float64)
        cursor = end

    if cursor != expected_rows:
        raise ValueError(
            f"{split_name} row count differs from manifest: "
            f"expected {expected_rows}, loaded {cursor}"
        )
    if not np.isfinite(features).all() or not np.isfinite(amounts).all():
        raise ValueError(f"{split_name} matrix contains non-finite values")
    return SplitMatrix(features=features, labels=labels, amounts=amounts)
