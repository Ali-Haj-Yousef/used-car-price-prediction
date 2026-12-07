"""
Sanity-check a logged MLflow model before tuning its hyperparameters.

Run from the repository root:
    python ml/src/check_model.py
    python ml/src/check_model.py --model-uri models:/used-car-price-model/1

Checks:
    1. The model loads from MLflow.
    2. It predicts on its own logged input example.
    3. It predicts a sensible price for a hand-made car.
    4. It survives edge cases (missing Levy, unseen manufacturer).
    5. It reproduces the test metrics that were logged by the training run.

Exit code is 0 when every check passes, 1 otherwise.
"""

import argparse
import sys
from typing import Any, Callable

import dagshub
import mlflow
import mlflow.pyfunc
import numpy as np
import pandas as pd
from mlflow.models import get_model_info
from mlflow.pyfunc import PyFuncModel
from mlflow.tracking import MlflowClient
from sklearn.model_selection import train_test_split
from train_model import (
    CATEGORICAL_FEATURES,
    DATA_PATH,
    NUMERIC_FEATURES,
    RANDOM_STATE,
    TARGET,
    TEST_SIZE,
    clean_features,
    evaluate,
)

DEFAULT_MODEL_URI = "models:/used-car-price-model/1"
METRIC_RTOL = 1e-6

SAMPLE_CAR: dict[str, Any] = {
    "Levy": 1399.0,
    "Prod. year": 2010.0,
    "Engine volume": 3.5,
    "Mileage": 186005.0,
    "Cylinders": 6.0,
    "Airbags": 12.0,
    "Turbo": 0.0,
    "Manufacturer": "LEXUS",
    "Model": "RX 450",
    "Category": "Jeep",
    "Leather interior": "Yes",
    "Fuel type": "Hybrid",
    "Gear box type": "Automatic",
    "Drive wheels": "4x4",
    "Doors": "04-May",
    "Wheel": "Left wheel",
    "Color": "Silver",
}


def predict(model: PyFuncModel, rows: pd.DataFrame) -> np.ndarray:
    """Return predictions as a float array."""
    return np.asarray(model.predict(rows), dtype="float64")


def is_valid_price(values: np.ndarray) -> bool:
    """Return True if every prediction is finite and positive."""
    return bool(np.all(np.isfinite(values)) and np.all(values > 0))


def check_input_example(model: PyFuncModel) -> str:
    """Predict on the input example stored with the model."""
    example = model.input_example
    if example is None:
        raise AssertionError("model has no logged input example")
    preds = predict(model, example)
    assert len(preds) == len(example), "prediction count mismatch"
    assert is_valid_price(preds), f"invalid predictions: {preds}"
    return f"{len(preds)} predictions, first = {preds[0]:.0f}"


def check_sample_car(model: PyFuncModel) -> str:
    """Predict the price of a hand-made car."""
    preds = predict(model, pd.DataFrame([SAMPLE_CAR]))
    assert is_valid_price(preds), f"invalid prediction: {preds}"
    return f"predicted price = {preds[0]:.0f}"


def check_edge_cases(model: PyFuncModel) -> str:
    """Missing Levy and an unseen manufacturer must still work."""
    missing_levy = {**SAMPLE_CAR, "Levy": np.nan}
    unseen = {**SAMPLE_CAR, "Manufacturer": "UNKNOWN_BRAND", "Model": "X"}
    preds = predict(model, pd.DataFrame([missing_levy, unseen]))
    assert is_valid_price(preds), f"invalid predictions: {preds}"
    return f"missing Levy = {preds[0]:.0f}, unseen brand = {preds[1]:.0f}"


def check_reproduces_logged_metrics(
    model: PyFuncModel, model_uri: str
) -> str:
    """Re-score the held-out split and compare with the logged metrics."""
    run_id = get_model_info(model_uri).run_id
    logged = MlflowClient().get_run(run_id).data.metrics

    df = clean_features(pd.read_csv(DATA_PATH))
    _, X_test, _, y_test = train_test_split(
        df[NUMERIC_FEATURES + CATEGORICAL_FEATURES],
        df[TARGET],
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
    )
    fresh = evaluate(y_test, np.maximum(0, predict(model, X_test)))

    for name in ("mae", "rmse", "r2"):
        assert np.isclose(
            fresh[name], logged[name], rtol=METRIC_RTOL
        ), f"{name}: recomputed {fresh[name]:.4f} vs logged {logged[name]:.4f}"
    return f"MAE {fresh['mae']:.1f} and R2 {fresh['r2']:.4f} match run {run_id[:8]}"


def main() -> int:
    """Run all checks and print one line per check."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-uri", default=DEFAULT_MODEL_URI)
    args = parser.parse_args()

    dagshub.init(
        repo_owner="Ali-Haj-Yousef",
        repo_name="used-car-price-prediction",
        mlflow=True,
    )

    model = mlflow.pyfunc.load_model(args.model_uri)
    print(f"PASS  loads model: {args.model_uri}")

    checks: list[tuple[str, Callable[[], str]]] = [
        ("input example", lambda: check_input_example(model)),
        ("sample car", lambda: check_sample_car(model)),
        ("edge cases", lambda: check_edge_cases(model)),
        (
            "reproduces logged metrics",
            lambda: check_reproduces_logged_metrics(model, args.model_uri),
        ),
    ]

    failures = 0
    for name, check in checks:
        try:
            print(f"PASS  {name}: {check()}")
        except AssertionError as error:
            failures += 1
            print(f"FAIL  {name}: {error}")

    print("\nAll checks passed." if not failures else f"\n{failures} failed.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
