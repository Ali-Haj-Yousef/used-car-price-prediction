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

Run on 2026-12-10 from the GitHub Actions tab, on the separate model
`used-car-price-model-staging`, as the assignment allows. The production
champion (`used-car-price-model` version 2) and the live site were not changed.
Every candidate is the team's model from `train_model.build_model()`, unchanged.

| # | PDF requirement | Workflow and inputs | Outcome | Staging champion | Held-out MAE: candidate / champion | Run |
|---|---|---|---|---|---|---|
| 1 | Initial release | Continuous training #3: `data-v1` | **promoted**: "candidate MAE 6680 passes the floor; no comparable champion" | none -> **v1** | 6,680.2 (v1 held-out rows) / none | [run #3](https://github.com/Ali-Haj-Yousef/used-car-price-prediction/actions/runs/48635346719) |
| 2 | v2 run that retrains, and a promotion | Continuous training #4: `data-v2` | **promoted**: "candidate MAE 6460 beats champion 6616 by 2.35%" | v1 -> **v2** | 6,460.3 / 6,615.6 | [run #4](https://github.com/Ali-Haj-Yousef/used-car-price-prediction/actions/runs/48640284249) |
| 3 | Champion retained (retraining rule) | Continuous training #5: `data-v2` | **retained**: "champion v2 already trained on data-v2 and still within its gates (MAE 6460): no retraining" | v2 -> v2 | not trained / 6,460.3 | [run #5](https://github.com/Ali-Haj-Yousef/used-car-price-prediction/actions/runs/48641380199) |
| 4 | Champion retained (promotion gate) | Continuous training #6: `data-v2`, force retrain | **rejected**: "candidate MAE 6460 vs champion 6460 (+0.00%) is below the required 1% improvement" | v2 -> v2 | 6,460.3 / 6,460.3 | [run #6](https://github.com/Ali-Haj-Yousef/used-car-price-prediction/actions/runs/48643150061) |
| 5 | Rollback | Rollback model #1: version `1` | **rolled back** and verified with predictions (12,134 USD and 13,483 USD) | v2 -> **v1** | - | [rollback #1](https://github.com/Ali-Haj-Yousef/used-car-price-prediction/actions/runs/48644750743) |

Each promoted or restored version was verified by loading it from the registry and
predicting two sample cars: v2 returned 13,446 USD and 16,336 USD, v1 returned
12,134 USD and 13,483 USD (the same values after promotion in run #3 and after the
rollback, confirming the restored model is the original v1). Run #3 scored v1 on
the 3,717 held-out rows of data-v1; runs #4-#6 score on the 3,670 held-out rows of
data-v2, which is why v1 shows 6,680.2 there and 6,615.6 in run #4. Each CT run is
logged in MLflow with its decision: run #3 as `296b08d119c74be69bfe74613b1369de`,
run #4 as `f7aac47608b24614a5fe17b17dd08d79`, #5 as `1afb62c336d24136aa4abc3c7c8bd29e`,
#6 as `5fb0c4065f374f598edf9419b9b03838`.

**What the runs show.** The retraining rule trains only when something changed
(run 2: a new dataset version) and otherwise keeps the champion (run 3). The
promotion gate only accepts a real improvement: the same model on cleaner v2 data
improved MAE by 2.35% and was promoted (run 2), while retraining on unchanged data
gave 0% and was rejected (run 4). Rollback moves the alias back to an earlier
approved version and verifies it (run 5).

**Notes.**
- Run #3 was started from the branch `fix/ct-dataset-source`, which fixed how the
  dataset is logged to MLflow, before that fix was merged into `main`. Runs #4-#6
  and the rollback ran from `main`.
- The two earlier failed runs (#1, #2) stopped before any registry change: the first
  because the DagsHub token had read-only access (fixed by granting write access),
  the second because of the dataset-logging issue above.
- After the rollback demonstration the staging champion is v1. Production still
  serves `used-car-price-model` version 2, reported by `/model-info`.
