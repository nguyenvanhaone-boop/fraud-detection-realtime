# ML-05: offline threshold, risk score and reason codes

Status: DONE for the offline ML scope, confirmed by the user on 2026-09-30.
This closes the validation-threshold and explanation deliverables. Calibration,
approval of operational/block thresholds and runtime integration remain pending
under the scoring/alert integration work (RT-01/API-02).

`ml/src/fraud_ml/reasons.py` provides an offline utility for converting an
uncalibrated model score into a display score from 0 to 100 and applying
explicit thresholds. `ml/src/fraud_ml/lightgbm_scoring.py` now loads the
hash-checked ML-04 text model and returns additive TreeSHAP contributions.

Reason codes describe ranking contributions from the model. They are not causal
claims and must be shown with `uncalibrated_ranking_score`. The explainer groups
cyclic hour/weekday terms and one-hot transaction types, verifies that SHAP
contributions reconstruct the model raw score, and returns `decision: null`.
`BLOCK_SIMULATED` is available only when a separately approved block threshold
is supplied.

ML-04's validation-only threshold is `0.0011758743`, with validation precision
`0.5522%` at the 80% recall floor. It remains an offline reference and is not
enabled in the API. Run `ml/scripts/explain_lightgbm.py` for a local JSON
explanation; the command never calls the network.
