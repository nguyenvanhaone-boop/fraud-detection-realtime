# ML-04 experiment notes

The candidate comparison used validation scores with the same train-fitted
preprocessing and temporal split. An initial balanced-weight run opened test
before screening began (validation AP 0.005604, test AP 0.035595). Consequently,
test is not a never-seen holdout for this development session. Subsequent
screening accessed train/validation only, with no test metric in its selection.

| scale_pos_weight | leaves | Validation PR-AUC | Observation |
|---:|---:|---:|---|
| 1 | 7 | 0.338608 (screening run) | strongest simple candidate |
| 1 | 15 | 0.335739 | no improvement |
| 1 | 31 | 0.332698 | no improvement |
| 1 | 63 | 0.328773 | no improvement |
| 10 | 7 | 0.337899 | no improvement |
| 10 | 15 | 0.270487 | no improvement |
| 10 | 31 | 0.284658 | no improvement |
| 10 | 63 | 0.277984 | no improvement |
| 100 | 7 | 0.003919 | unstable over-weighting |
| 100 | 15 | 0.050640 | unstable over-weighting |
| 100 | 31 | 0.079245 | unstable over-weighting |
| 100 | 63 | 0.079409 | unstable over-weighting |
| 612.6 | 7 | 0.040301 | collapsed ranking |
| 612.6 | 15 | 0.003759 | collapsed ranking |
| 612.6 | 31 | 0.008189 | collapsed ranking |
| 612.6 | 63 | 0.000687 | collapsed ranking |

The final reproducible run uses `scale_pos_weight=1`, 7 leaves and early
stopping; it reached validation PR-AUC 0.340137 at iteration 154. These are
screening experiments (300 rounds, patience 30, learning rate .05, minimum
leaf size 100, L2=1, seed 42, four threads). Screening used the default binary
loss plus average precision stopping; the final trainer explicitly stops on
average precision only with patience 40. Repeated final runs during CLI/export
repairs reproduced the same metrics; these are not independent evaluations.
The threshold is selected before test access within each run. Further quality
claims need a fresh temporal holdout; the current result is a development
comparison, without confidence intervals or production validation.
