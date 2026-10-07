import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from test_lightgbm import experiment  # Reuse the small temporal training fixture.
import train_lightgbm as trainer
from explain_lightgbm import main as explain_cli
from fraud_ml.lightgbm_scoring import LightGBMScorer, grouped_contributions


@pytest.fixture
def trained(experiment):
    argv, _ = experiment
    trainer.main(argv)
    return trainer.parse_args(argv)


def load(args):
    return LightGBMScorer(args.artifact, args.model, args.preprocessor, args.manifest)


def test_explanation_reconstructs_score_without_applying_policy(trained):
    scorer = load(trained)
    for kind in ("TRANSFER", "PAYMENT", "CASH_OUT", "CASH_IN", "DEBIT"):
        result = scorer.explain(step=4, transaction_type=kind, amount="1510")
        explanation = result["explanation"]
        raw = explanation["base_value"] + sum(g["contribution"] for g in explanation["groups"])
        assert raw == pytest.approx(explanation["raw_score"], abs=1e-8)
        assert 1 / (1 + math.exp(-raw)) == pytest.approx(result["model_score"])
        assert result["decision"] is None and result["operational_threshold"] is None
        assert len(explanation["reason_codes"]) <= 3
        assert all(g["contribution"] > 0 for g in explanation["reason_codes"])
        assert len({g["group"] for g in explanation["reason_codes"]}) == len(explanation["reason_codes"])
    assert scorer.explain(step=4, transaction_type="DEBIT", amount="1510") == result


def test_grouping_keeps_negative_effects_and_cancels_cyclic_terms():
    names = ["amount_log1p", "hour_sin", "hour_cos", "weekday_sin", "weekday_cos", "type_TRANSFER"]
    groups = grouped_contributions(names, [1, 3, -4, 0, 0, 2])
    assert [g["contribution"] for g in groups] == [1, -1, 0, 2]


@pytest.mark.parametrize("name", ["model", "preprocessor", "manifest"])
def test_modified_artifact_file_is_rejected(trained, name):
    path = getattr(trained, name)
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="SHA-256"):
        load(trained)


@pytest.mark.parametrize("mutation", ["feature_names", "model_sha256", "version", "score_semantics", "split_ranges"])
def test_metadata_mismatch_is_rejected(trained, mutation):
    metadata = json.loads(trained.artifact.read_text())
    if mutation == "feature_names":
        metadata[mutation].reverse()
    elif mutation == "split_ranges":
        metadata["contracts"][mutation] = {}
    else:
        metadata[mutation] = "wrong"
    trained.artifact.write_text(json.dumps(metadata))
    with pytest.raises(ValueError):
        load(trained)


def test_invalid_transaction_and_top_k_are_rejected(trained):
    scorer = load(trained)
    for change in ({"step": True}, {"step": 0}, {"step": 2**31}, {"transaction_type": "UNKNOWN"},
                   {"amount": "nan"}, {"amount": "-1"}, {"amount": "1.001"}, {"amount": "1e100"},
                   {"top_k": True}, {"top_k": 2.5}, {"top_k": 0}):
        with pytest.raises(ValueError):
            scorer.explain(**({"step": 1, "transaction_type": "PAYMENT", "amount": "10"} | change))


def test_non_additive_contributions_fail_closed(trained, monkeypatch):
    scorer = load(trained)
    predict = scorer.model.predict

    def corrupted(*args, **kwargs):
        result = predict(*args, **kwargs)
        if kwargs.get("pred_contrib"):
            result[0, -1] += 1
        return result

    monkeypatch.setattr(scorer.model, "predict", corrupted)
    with pytest.raises(ValueError, match="reconstruct"):
        scorer.explain(step=1, transaction_type="PAYMENT", amount="1")


def test_cli_json_and_missing_artifact_error(trained, capsys):
    capsys.readouterr()
    argv = ["--step", "4", "--type", "TRANSFER", "--amount", "1510",
            "--artifact", str(trained.artifact), "--model", str(trained.model),
            "--preprocessor", str(trained.preprocessor), "--manifest", str(trained.manifest)]
    assert explain_cli(argv) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["mode"] == "offline_explanation"
    assert explain_cli(argv + ["--model", str(trained.model.parent / "missing.txt")]) == 1
    output = capsys.readouterr()
    assert output.out == "" and "Explanation failed" in output.err
