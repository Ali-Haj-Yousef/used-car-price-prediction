# Experiments, quality gates and the production model

All runs are tracked on the team's shared MLflow server on DagsHub
(<https://dagshub.com/Ali-Haj-Yousef/used-car-price-prediction>, experiment
`Used_Car_Price_Prediction`).

- **Training runs** (`ml/src/train_model.py`) log the Git commit, dataset version,
  hyperparameters, metrics, the model and the metrics file.
- **Continuous-training runs** (`ml/src/continuous_training.py`) additionally log
  the DVC md5 of the snapshot, the split rule, the gates, the champion's and the
  candidate's scores on the same held-out rows, the retraining and promotion
  decision with its reason, and the registry versions before and after
  (`ct_decision.json`).

## Primary metric: MAE in USD (lower is better)

The web app shows one number, an estimated price. **Mean absolute error** is the
average number of dollars that estimate is off by: it is what a user feels, and
it is easy to explain. It is also less dominated than RMSE by the few extreme
listings in the data. RMSE and R2 are logged as secondary metrics.

## Production model

`HistGradientBoostingRegressor` in a scikit-learn pipeline (`train_model.build_model`):
numeric features pass through with missing values handled natively, categorical
features are ordinal-encoded with rare categories grouped, and the target is
modelled as `log1p(price)` with the inverse inside the model, so it predicts
dollars. The current production champion is **version 2** of
`used-car-price-model`, trained by the team with `train_model.py`.

## Quality gates (fixed in `ml/src/promotion.py` before any evaluation)

| Gate | Value | Purpose |
|---|---|---|
| Quality floor | MAE <= 7,000 USD | A model worse than this is never served |
| Minimum improvement | at least 1% lower MAE than the champion | Small, noisy gains do not replace the champion |
| Degradation trigger | champion MAE above 105% of its recorded MAE | Retrain when the champion gets worse on current data |

**Retraining rule.** Train a candidate when there is no champion yet, when the
champion predates the fixed split, when a new validated dataset version arrives,
when the champion falls below the floor or degrades by more than 5%, or when an
operator forces it. Otherwise keep the champion and log why.

**Promotion rule.** Promote only if the candidate passes the floor **and** beats
the champion by at least 1% on the same held-out rows. A passing candidate is
registered as a version tagged `approved=true` with its dataset version, DVC md5,
split rule and evaluation MAE, and receives the `champion` alias. A failing
candidate is logged with the reason, and the champion stays.

**Candidates use the team's model unchanged.** Every candidate is built with
`train_model.build_model()` and the hyperparameters defined in `train_model.py`,
exactly as the team designed them. CT does not tune or modify the model; it only
retrains that same recipe on the selected dataset version and decides, with the
gates above, whether the result should be served.

**Existing champion (version 2).** It was trained before the fixed split with a
random split, so it may have seen some of the held-out rows, which makes its score
optimistic. CT still compares against it and never replaces it unconditionally: a
candidate must beat its flattered score. This protects the production model,
and the comparison favours the incumbent.

## Evidence

Development measurements on the fixed content-hash split, scored on the 3,670
held-out v2 rows. The official numbers are the ones logged by the CT runs below.

| Model (team recipe, unchanged) | Trained on | MAE (USD) | RMSE | R2 |
|---|---|---|---|---|
| Baseline | v1 training rows | ~6,616 | ~13,025 | ~0.47 |
| Baseline | v2 training rows | ~6,460 | ~12,283 | ~0.53 |

- The same model trained on the cleaned v2 data improves MAE by about 2.3% over
  v1 on the same rows, so a v2 run passes the 1% gate: the improvement comes from
  the data, not from changing the model.
- Every candidate is well inside the 7,000 USD floor.
- An earlier ID-based split gave lower errors (about 5,900-6,100), because the same
  car posted under two IDs could land in both training and evaluation. The
  content-hash split removes that leak, so these numbers are the honest ones.

## Demonstrations

Run from the GitHub Actions tab. Demonstrations use the separate model
`used-car-price-model-staging`, as the assignment allows, so the production
champion and the live site are untouched. A final run against
`used-car-price-model` shows the same rules on production.

| # | Workflow and inputs | Expected outcome | Result | Champion before -> after | Candidate / champion MAE | Run link |
|---|---|---|---|---|---|---|
| 1 | Continuous training: `data-v1`, staging | Initial release: baseline trained and promoted | | | | |
| 2 | Continuous training: `data-v2`, staging | New version triggers retraining; candidate promoted | | | | |
| 3 | Continuous training: `data-v2`, staging | Champion retained (no new data; reason logged) | | | | |
| 4 | Continuous training: `data-v2`, staging, force retrain | Same recipe on the same data gives no improvement: rejected by the 1% gate; champion retained | | | | |
| 5 | Rollback model: version from run 1, staging | Alias moved back and verified with predictions | | | | |
| 6 | Continuous training: `data-v2`, production (optional) | Candidate compared with production v2; promoted only if it beats it | | | | |
