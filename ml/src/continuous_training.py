"""Continuous training for the used-car price model.

    python ml/src/continuous_training.py --dataset-version data-v2 [--force-retrain]

Expects the selected DVC snapshot at data/versioned/car_price_prediction.csv
(the CT workflow pulls it from Azure first). Steps:

1. Validate the release against the data contract and check that the fixed
   train / evaluation split is disjoint. Any failure stops the run here,
   before the registry or production changes.
2. Score the current champion on the held-out evaluation cars and apply the
   retraining rule (promotion.should_retrain).
3. If the rule triggers, train a candidate (a baseline for the first release,
   a tuned model afterwards) on the training cars only, and score it on the
   same evaluation cars.
4. Apply the promotion gates (promotion.should_promote). A passing candidate
   is registered as an approved version and receives the champion alias; a
   failing one is logged with the reason and the champion is kept.

Every run is logged to MLflow with the Git commit, dataset version, DVC hash,
gates, metrics and the decision. Results are written to GITHUB_OUTPUT.
"""

import argparse
import itertools
import json
import sys

import mlflow
import mlflow.pyfunc
import mlflow.sklearn
import numpy as np
import pandas as pd
import registry
from data_contract import validate
from mlflow.data.pandas_dataset import from_pandas
from mlflow.models import infer_signature
from promotion import GATES, HIGHER_IS_BETTER, PRIMARY_METRIC, should_promote, should_retrain
from splits import SPLIT_RULE, check_separation, train_eval_split, tuning_split
from train_model import (
    CATEGORICAL_FEATURES,
    DATA_PATH,
    MODEL_ARTIFACT_PATH,
    MODEL_PARAMS,
    NUMERIC_FEATURES,
    TARGET,
    build_model,
    clean_features,
    dataset_md5,
    evaluate,
    get_git_commit,
)

FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Searched on a validation slice of the training cars only.
TUNING_GRID = {
    "learning_rate": [0.05, 0.1],
    "max_iter": [400, 800],
    "max_leaf_nodes": [31, 63],
    "min_samples_leaf": [10, 20],
    "l2_regularization": [0.0, 1.0],
}


def score(predict, frame: pd.DataFrame) -> dict[str, float]:
    return evaluate(frame[TARGET], np.maximum(0, predict(frame[FEATURES])))


def make_model(params: dict):
    model = build_model()
    if params:
        model.regressor.set_params(**{f"regressor__{k}": v for k, v in params.items()})
    return model


def tune(train: pd.DataFrame) -> tuple[dict, float]:
    fit, validation = tuning_split(train)
    best_params, best_mae = {}, float("inf")
    for values in itertools.product(*TUNING_GRID.values()):
        params = dict(zip(TUNING_GRID, values))
        model = make_model(params).fit(fit[FEATURES], fit[TARGET])
        mae = score(model.predict, validation)["mae"]
        if mae < best_mae:
            best_params, best_mae = params, mae
    return best_params, best_mae


def step(title: str) -> None:
    print(f"\n=== {title} ===", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset-version", required=True, help="e.g. data-v1, data-v2")
    parser.add_argument("--force-retrain", action="store_true")
    args = parser.parse_args()
    dataset_version = args.dataset_version
    md5 = dataset_md5()
    commit = get_git_commit()

    # 1. Fetch (done by the workflow) and validate the release.
    step(f"1. Validate {dataset_version} (DVC md5 {md5})")
    if not DATA_PATH.exists():
        print(f"Dataset not found at {DATA_PATH}; run `dvc pull` first.")
        registry.write_outputs(outcome="invalid", promoted="false")
        return 1
    raw = pd.read_csv(DATA_PATH)
    errors = validate(raw)
    df = clean_features(raw)
    train, evaluation = train_eval_split(df)
    try:
        check_separation(train, evaluation)
    except ValueError as exc:
        errors.append(str(exc))
    if errors:
        for error in errors:
            print(f"  CONTRACT VIOLATION: {error}")
        print("Stopping before any registry or production change.")
        registry.write_outputs(outcome="invalid", promoted="false", reason="; ".join(errors))
        return 1
    print(f"  {len(raw)} rows valid; {len(train)} training / {len(evaluation)} held-out "
          f"evaluation cars ({SPLIT_RULE}), no overlap")

    # 2. Evaluate the champion and decide whether to train.
    step("2. Evaluate the current champion")
    client = registry.configure()
    champion = registry.get_champion(client)
    champion_metrics = None
    if champion:
        model = mlflow.pyfunc.load_model(f"models:/{registry.MODEL_NAME}/{champion.version}")
        champion_metrics = score(model.predict, evaluation)
        print(f"  champion v{champion.version} (trained on {champion.dataset_version or 'unknown'}): "
              f"MAE {champion_metrics['mae']:.1f} on the held-out cars")
        if not champion.comparable:
            print("  note: this champion predates the fixed split and may have seen some of "
                  "these cars, so its score is optimistic; a candidate must still beat it")
    else:
        print(f"  no champion for {registry.MODEL_NAME} yet")
    champion_mae = champion_metrics["mae"] if champion_metrics else None
    retrain = should_retrain(champion, dataset_version, champion_mae, args.force_retrain)
    print(f"  retraining rule: {'TRAIN' if retrain.act else 'SKIP'} - {retrain.reason}")

    summary = {
        "dataset_version": dataset_version,
        "dvc_md5": md5,
        "git_commit": commit,
        "split_rule": SPLIT_RULE,
        "gates": GATES.as_dict(),
        "primary_metric": PRIMARY_METRIC,
        "higher_is_better": HIGHER_IS_BETTER,
        "registered_model": registry.MODEL_NAME,
        "champion_before": champion.version if champion else None,
        "champion_comparable": bool(champion and champion.comparable),
        "champion_metrics": champion_metrics,
        "retrain": retrain.act,
        "retrain_reason": retrain.reason,
    }
    outcome, reason = "retained", retrain.reason
    new_version = champion.version if champion else ""

    with mlflow.start_run(run_name=f"ct-{dataset_version}") as run:
        mlflow.set_tags({
            "ct_run": "true",
            "git_commit": commit,
            "dataset_version": dataset_version,
            "dvc_md5": md5,
            "split_rule": SPLIT_RULE,
            "registered_model": registry.MODEL_NAME,
            "champion_version_before": champion.version if champion else "none",
            "champion_comparable": str(bool(champion and champion.comparable)).lower(),
            "retrain_decision": "train" if retrain.act else "skip",
            "retrain_reason": retrain.reason,
        })
        mlflow.log_params({
            "dataset_version": dataset_version,
            "dvc_md5": md5,
            "force_retrain": args.force_retrain,
            **{f"gate_{k}": v for k, v in GATES.as_dict().items()},
        })
        mlflow.log_metrics({"train_rows": len(train), "eval_rows": len(evaluation)})
        if champion_metrics:
            mlflow.log_metrics({f"champion_eval_{k}": v for k, v in champion_metrics.items()})
        mlflow.log_input(
            from_pandas(df, source=f"dvc:{md5}", name=f"car_price_prediction@{dataset_version}",
                        targets=TARGET),
            context="training",
        )

        if retrain.act:
            # 3. Train a candidate on the training cars and compare.
            baseline = champion is None
            step("3. Train and evaluate a " + ("baseline" if baseline else "tuned") + " candidate")
            if baseline:
                params = {}
            else:
                params, validation_mae = tune(train)
                mlflow.log_metric("tuning_validation_mae", validation_mae)
                print(f"  best settings on the validation slice: {params} (MAE {validation_mae:.1f})")
            mlflow.log_params({"candidate_type": "baseline" if baseline else "tuned",
                               **MODEL_PARAMS, **params})
            model = make_model(params).fit(train[FEATURES], train[TARGET])
            candidate_metrics = score(model.predict, evaluation)
            mlflow.log_metrics({f"eval_{k}": v for k, v in candidate_metrics.items()})
            summary["candidate_metrics"] = candidate_metrics
            print(f"  candidate MAE {candidate_metrics['mae']:.1f} on the same held-out cars")

            # 4. Promotion gates.
            step("4. Promotion decision")
            decision = should_promote(candidate_metrics["mae"], champion_mae)
            reason = decision.reason
            print(f"  {'PROMOTE' if decision.act else 'REJECT'} - {decision.reason}")
            signature = infer_signature(train[FEATURES], model.predict(train[FEATURES].head(50)))
            mlflow.sklearn.log_model(
                sk_model=model,
                artifact_path=MODEL_ARTIFACT_PATH,
                signature=signature,
                input_example=train[FEATURES].head(5),
                serialization_format=mlflow.sklearn.SERIALIZATION_FORMAT_CLOUDPICKLE,
            )
            if decision.act:
                registered = mlflow.register_model(
                    f"runs:/{run.info.run_id}/{MODEL_ARTIFACT_PATH}", registry.MODEL_NAME
                )
                new_version = str(registered.version)
                for key, value in {
                    "approved": "true",
                    "ct_dataset_version": dataset_version,
                    "ct_dvc_md5": md5,
                    "ct_split": SPLIT_RULE,
                    "ct_eval_mae": f"{candidate_metrics['mae']:.4f}",
                    "git_commit": commit,
                    "ct_run_id": run.info.run_id,
                }.items():
                    client.set_model_version_tag(registry.MODEL_NAME, new_version, key, value)
                client.set_registered_model_alias(registry.MODEL_NAME, registry.ALIAS, new_version)
                outcome = "promoted"
                print(f"  registered version {new_version} and moved '{registry.ALIAS}' to it")
            else:
                outcome = "rejected"
                print(f"  champion v{new_version or 'none'} is kept")

        mlflow.set_tags({
            "ct_outcome": outcome,
            "ct_decision_reason": reason,
            "champion_version_after": new_version or "none",
        })
        summary.update(outcome=outcome, reason=reason, champion_after=new_version,
                       mlflow_run_id=run.info.run_id)
        mlflow.log_dict(summary, "ct_decision.json")

    step("Result")
    print(json.dumps(summary, indent=2, default=str))
    registry.write_outputs(
        outcome=outcome,
        promoted="true" if outcome == "promoted" else "false",
        champion_version=new_version,
        previous_version=champion.version if champion else "",
        reason=reason,
    )
    registry.write_summary(
        f"### Continuous training: {dataset_version} ({registry.MODEL_NAME})\n\n"
        f"| | |\n|---|---|\n"
        f"| Outcome | **{outcome}** |\n| Reason | {reason} |\n"
        f"| Champion before | {champion.version if champion else 'none'} |\n"
        f"| Champion after | {new_version or 'none'} |\n"
        f"| Champion MAE (held-out) | {champion_mae if champion_mae is None else round(champion_mae, 1)} |\n"
        f"| Candidate MAE (held-out) | "
        f"{round(summary['candidate_metrics']['mae'], 1) if 'candidate_metrics' in summary else '-'} |\n"
        f"| DVC md5 | `{md5}` |\n| MLflow run | `{summary['mlflow_run_id']}` |\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
