# ML-04 LightGBM model v1

LightGBM uses the locked PaySim temporal split and the existing train-fitted
stateless preprocessor. `isFraud` is the label only. `isFlaggedFraud`, balances
and account IDs are excluded from features; stress is never used for selection.

## Training

- Best iteration: `154` of `300`.
- Learning rate: `0.05`; leaves: `7`;
  minimum data per leaf: `100`.
- Positive class weight: `1.000000`, selected on validation.
- Early stopping uses average precision only; validation prevalence is unchanged.
- Threshold: `0.0011758743`, selected on validation only for recall
  floor `80.00%`.
- Compared with Logistic Regression baseline, PR-AUC lift is
  `5.31x` on validation and
  `2.16x` on test.

## Results

| Split | PR-AUC | Precision | Recall | F1 | Alert rate |
|---|---:|---:|---:|---:|---:|
| Validation | 0.340137 | 0.5522% | 80.0000% | 0.010968 | 8.6008% |
| Test | 0.238533 | 2.5002% | 83.9526% | 0.048557 | 13.0527% |

At the fixed top-0.50% review budget, validation
precision/recall are `5.0456%` / `42.5000%`;
test precision/recall are `32.2938%` / `41.5455%`.
The output is an uncalibrated ranking score, not a fraud probability. The model
artifact is local and ignored by Git because it is generated from PaySim.

Confusion matrix (TN, FP, FN, TP):

- Validation: {'true_negative': 862047, 'false_positive': 80682, 'false_negative': 112, 'true_positive': 448}.
- Test: {'true_negative': 830140, 'false_positive': 121594, 'false_negative': 596, 'true_positive': 3118}.

## Reproduction and limitations

Run `.venv/bin/python ml/scripts/train_lightgbm.py` after installing
`ml/requirements.txt` and restoring the hash-verified PaySim CSV. Model SHA-256:
`E0B19BF1B8E47E9807E9BF4BA670EF9C725B150EDF9CE6F759FDDD29F04AEEE9`. The report is a point estimate without confidence
intervals. See `ml04_experiments.md` for validation search and test-access history.
The 80% recall threshold is offline only: review volume remains high. Deployment,
calibration and operational thresholds remain ML-05/owner review tasks.
