"""Leakage-safe metrics and validation-only threshold selection."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)


def _validated_evaluation_arrays(
    labels: np.ndarray,
    scores: np.ndarray,
    amounts: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    raw_labels = np.asarray(labels)
    y_score = np.asarray(scores, dtype=np.float64)
    if (
        raw_labels.ndim != 1
        or y_score.ndim != 1
        or raw_labels.shape != y_score.shape
    ):
        raise ValueError("labels and scores must be one-dimensional with equal length")
    try:
        numeric_labels = raw_labels.astype(np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError("labels must be finite binary integers") from exc
    if (
        numeric_labels.size == 0
        or not np.isfinite(numeric_labels).all()
        or (numeric_labels % 1 != 0).any()
        or set(np.unique(numeric_labels)) - {0.0, 1.0}
    ):
        raise ValueError("labels must be a non-empty binary vector")
    y_true = numeric_labels.astype(np.int8)
    if not np.isfinite(y_score).all() or ((y_score < 0) | (y_score > 1)).any():
        raise ValueError("scores must be finite and within [0, 1]")

    amount_values = None
    if amounts is not None:
        amount_values = np.asarray(amounts, dtype=np.float64)
        if amount_values.shape != y_true.shape:
            raise ValueError("amounts must match labels")
        if not np.isfinite(amount_values).all() or (amount_values < 0).any():
            raise ValueError("amounts must be finite and non-negative")
    return y_true, y_score, amount_values


def select_threshold_for_target_recall(
    labels: np.ndarray,
    scores: np.ndarray,
    *,
    target_recall: float = 0.80,
) -> dict[str, float]:
    """Choose maximum validation precision while meeting a recall floor."""

    if not 0.0 < target_recall <= 1.0:
        raise ValueError("target recall must be within (0, 1]")
    y_true, y_score, _ = _validated_evaluation_arrays(labels, scores)
    if np.unique(y_true).size != 2:
        raise ValueError("threshold selection requires both classes")

    precision, recall, thresholds = precision_recall_curve(y_true, y_score)
    eligible = np.flatnonzero(recall[:-1] >= target_recall)
    if eligible.size == 0:
        raise RuntimeError("no threshold satisfies target recall")
    best_precision = float(precision[eligible].max())
    tied = eligible[precision[eligible] == best_precision]
    selected_index = int(tied[-1])
    return {
        "value": float(thresholds[selected_index]),
        "target_recall": float(target_recall),
        "validation_precision": float(precision[selected_index]),
        "validation_recall": float(recall[selected_index]),
    }


def classification_metrics(
    labels: np.ndarray,
    scores: np.ndarray,
    *,
    threshold: float,
    amounts: np.ndarray | None = None,
) -> dict[str, object]:
    y_true, y_score, amount_values = _validated_evaluation_arrays(
        labels, scores, amounts
    )
    if np.unique(y_true).size != 2:
        raise ValueError("classification metrics require both classes")
    if not np.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be finite and within [0, 1]")
    predicted = (y_score >= threshold).astype(np.int8)
    true_negative, false_positive, false_negative, true_positive = confusion_matrix(
        y_true, predicted, labels=[0, 1]
    ).ravel()

    positive_amount_recall = None
    if amount_values is not None:
        total_fraud_amount = float(amount_values[y_true == 1].sum())
        positive_amount_recall = (
            float(amount_values[(y_true == 1) & (predicted == 1)].sum())
            / total_fraud_amount
            if total_fraud_amount > 0
            else None
        )

    prevalence = float(y_true.mean())
    average_precision = float(average_precision_score(y_true, y_score))
    return {
        "rows": int(y_true.size),
        "fraud": int(y_true.sum()),
        "prevalence": prevalence,
        "average_precision_pr_auc": average_precision,
        "ap_lift_over_prevalence": average_precision / prevalence,
        "roc_auc": (
            float(roc_auc_score(y_true, y_score))
            if np.unique(y_true).size == 2
            else None
        ),
        "threshold": float(threshold),
        "precision": float(precision_score(y_true, predicted, zero_division=0)),
        "recall": float(recall_score(y_true, predicted, zero_division=0)),
        "f1": float(f1_score(y_true, predicted, zero_division=0)),
        "alert_rate": float(predicted.mean()),
        "amount_weighted_recall": positive_amount_recall,
        "confusion_matrix": {
            "true_negative": int(true_negative),
            "false_positive": int(false_positive),
            "false_negative": int(false_negative),
            "true_positive": int(true_positive),
        },
    }


def metrics_at_top_rate(
    labels: np.ndarray,
    scores: np.ndarray,
    *,
    top_rate: float = 0.005,
) -> dict[str, float | int]:
    """Measure ranking quality when reviewing only the highest-score fraction."""

    if not 0.0 < top_rate <= 1.0:
        raise ValueError("top rate must be within (0, 1]")
    y_true, y_score, _ = _validated_evaluation_arrays(labels, scores)
    selected_count = max(1, int(np.ceil(y_true.size * top_rate)))
    selected = np.argpartition(y_score, -selected_count)[-selected_count:]
    captured = int(y_true[selected].sum())
    total_positive = int(y_true.sum())
    return {
        "requested_top_rate": float(top_rate),
        "selected_rows": selected_count,
        "actual_top_rate": float(selected_count / y_true.size),
        "precision": float(captured / selected_count),
        "recall": float(captured / total_positive) if total_positive else 0.0,
    }
