import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fraud_ml.reasons import RiskPolicyError, classify_score, linear_reason_codes, risk_score


@pytest.mark.parametrize("value, expected", [(0.0, 0.0), (0.451124544, 45.11), (1.0, 100.0)])
def test_risk_score_is_bounded_display_value(value, expected):
    assert risk_score(value) == expected


@pytest.mark.parametrize("value", [-0.01, 1.01, np.nan, np.inf, True, False, "not-a-score"])
def test_risk_score_rejects_invalid_model_values(value):
    with pytest.raises(RiskPolicyError):
        risk_score(value)


def test_classification_requires_explicit_block_policy():
    assert classify_score(0.2, review_threshold=0.45) == "APPROVE"
    assert classify_score(0.45, review_threshold=0.45) == "REVIEW"
    assert classify_score(0.91, review_threshold=0.45, block_threshold=0.9) == "BLOCK_SIMULATED"
    assert classify_score(0.91, review_threshold=0.45) == "REVIEW"


@pytest.mark.parametrize("kwargs", [
    {"review_threshold": -0.1},
    {"review_threshold": 0.8, "block_threshold": 0.8},
    {"review_threshold": 0.8, "block_threshold": 0.7},
    {"review_threshold": 0.8, "block_threshold": np.inf},
    {"review_threshold": True},
    {"review_threshold": 0.8, "block_threshold": False},
    {"review_threshold": "not-a-threshold"},
])
def test_classification_rejects_invalid_thresholds(kwargs):
    with pytest.raises(RiskPolicyError):
        classify_score(0.5, **kwargs)


def test_reason_codes_rank_positive_contributions_and_tie_break_stably():
    result = linear_reason_codes(["type_TRANSFER", "amount_log1p", "hour_cos", "ignored"], [1.0, 2.0, -1.0, 9.0], [0.4, 0.2, -2.0, 0.0], top_k=3)
    assert result == [
        {"code": "MODEL_HOUR_COS_INCREASES_SCORE", "feature": "hour_cos", "contribution": 2.0},
        {"code": "MODEL_AMOUNT_LOG1P_INCREASES_SCORE", "feature": "amount_log1p", "contribution": 0.4},
        {"code": "MODEL_TYPE_TRANSFER_INCREASES_SCORE", "feature": "type_TRANSFER", "contribution": 0.4},
    ]


@pytest.mark.parametrize("values", [([], [], []), (["x"], [1.0], [1.0, 2.0]), (["x", "x"], [1.0, 1.0], [1.0, 1.0]), (["x"], [np.nan], [1.0])])
def test_reason_codes_reject_malformed_inputs(values):
    with pytest.raises(RiskPolicyError):
        linear_reason_codes(*values)


@pytest.mark.parametrize("top_k", [0, 1.5, True, "3", 21])
def test_reason_codes_reject_invalid_top_k(top_k):
    with pytest.raises(RiskPolicyError):
        linear_reason_codes(["x"], [1.0], [1.0], top_k=top_k)


def test_small_amount_with_negative_coefficient_does_not_claim_large_amount():
    result = linear_reason_codes(["amount_log1p"], [-1.0], [-2.0])
    assert result[0]["code"] == "MODEL_AMOUNT_LOG1P_INCREASES_SCORE"
    with pytest.raises(RiskPolicyError, match="finite"):
        linear_reason_codes(["x"], [1e308], [1e308])


@pytest.mark.parametrize("value", [True, False, np.bool_(True), np.bool_(False),
                                  None, "bad", "0.5", b"0.5", 0.5 + 0j,
                                  np.complex128(0.5), [], np.array([0.5]),
                                  np.array(0.5), 10**1000, np.nan, np.inf])
def test_policy_rejects_invalid_scalars_in_every_position(value):
    with pytest.raises(RiskPolicyError):
        risk_score(value)
    with pytest.raises(RiskPolicyError):
        classify_score(value, review_threshold=0.5)
    with pytest.raises(RiskPolicyError):
        classify_score(0.6, review_threshold=value)
    # None explicitly means no block policy, so it is a valid optional value.
    if value is not None:
        with pytest.raises(RiskPolicyError):
            classify_score(0.6, review_threshold=0.5, block_threshold=value)


def test_decisions_use_unrounded_score_and_inclusive_thresholds():
    below_review = np.nextafter(0.5, 0.0)
    below_block = np.nextafter(0.9, 0.0)
    assert risk_score(below_review) == risk_score(0.5) == 50.0
    assert classify_score(below_review, review_threshold=0.5) == "APPROVE"
    assert classify_score(np.float64(0.5), review_threshold=0.5) == "REVIEW"
    assert classify_score(below_block, review_threshold=0.5, block_threshold=0.9) == "REVIEW"
    assert classify_score(0.9, review_threshold=0.5, block_threshold=0.9) == "BLOCK_SIMULATED"
    assert classify_score(1, review_threshold=0.5, block_threshold=None) == "REVIEW"
    assert classify_score(0, review_threshold=0) == "REVIEW"
    assert classify_score(1, review_threshold=1) == "REVIEW"
