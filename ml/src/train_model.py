"""
Train a compact, fast used-car price model and track it with MLflow.

Model: HistGradientBoostingRegressor (about 1 MB, trains in seconds).

Run from the repository root:
    python ml/src/train_model.py

Input:
    data/versioned/car_price_prediction.csv

Outputs:
    ml/models/preprocessed_model.joblib
    ml/results/preprocessed_metrics.json
    MLflow run (params, metrics, dataset, model) on DagsHub

The original CSV is never modified.
"""

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import dagshub
import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from mlflow.data.pandas_dataset import from_pandas
from mlflow.models import infer_signature
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = ROOT / "data" / "versioned" / "car_price_prediction.csv"
MODEL_DIR = ROOT / "ml" / "models"
RESULTS_DIR = ROOT / "ml" / "results"

TARGET = "Price"
TEST_SIZE = 0.20
RANDOM_STATE = 42
RARE_CATEGORY_MIN_FREQUENCY = 10

MODEL_NAME = "HistGradientBoostingRegressor"
EXPERIMENT_NAME = "Used_Car_Price_Prediction"
RUN_NAME = "HistGB_Tuning_06"
MODEL_ARTIFACT_PATH = "used-car-price-model"
REGISTERED_MODEL_NAME = "used-car-price-model"

MODEL_PARAMS: dict[str, Any] = {
    "max_iter": 400,
    "learning_rate": 0.05,
    "random_state": RANDOM_STATE,
}

NUMERIC_FEATURES = [
    "Levy",
    "Prod. year",
    "Engine volume",
    "Mileage",
    "Cylinders",
    "Airbags",
    "Turbo",
]

CATEGORICAL_FEATURES = [
    "Manufacturer",
    "Model",
    "Category",
    "Leather interior",
    "Fuel type",
    "Gear box type",
    "Drive wheels",
    "Doors",
    "Wheel",
    "Color",
]


def clean_features(df: pd.DataFrame) -> pd.DataFrame:
    """Convert raw dataset columns into usable model features."""
    df = df.copy()

    # Invalid Levy values such as '-' become NaN.
    df["Levy"] = pd.to_numeric(
        df["Levy"].replace("-", np.nan),
        errors="coerce",
    )

    # Extract Turbo before Engine volume is reduced to a number.
    engine_text = df["Engine volume"].astype("string")
    df["Turbo"] = engine_text.str.contains(
        "turbo", case=False, na=False
    ).astype(int)

    df["Engine volume"] = pd.to_numeric(
        engine_text.str.extract(r"(\d+(?:\.\d+)?)", expand=False),
        errors="coerce",
    )

    # Remove units and convert Mileage.
    df["Mileage"] = pd.to_numeric(
        df["Mileage"]
        .astype("string")
        .str.replace(r"[^\d.]", "", regex=True),
        errors="coerce",
    )

    for column in ["Prod. year", "Cylinders", "Airbags"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    # Floats everywhere: keeps the MLflow signature free of integer
    # columns that could not represent missing values at inference.
    df[NUMERIC_FEATURES] = df[NUMERIC_FEATURES].astype("float64")

    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")

    # Remove rows with invalid or non-positive target values.
    df = df.dropna(subset=[TARGET])
    df = df[df[TARGET] > 0]

    return df


def build_model() -> TransformedTargetRegressor:
    """Build the preprocessing + gradient boosting pipeline.

    Numeric columns pass through untouched because the regressor
    handles NaN natively. Categorical columns become integer codes
    that the regressor treats as true categories: rare values are
    grouped together, and unseen or missing values map to -1, which
    the regressor reads as missing.

    The log1p / expm1 target transform lives inside the model, so the
    saved (and MLflow-logged) model predicts prices directly.
    """
    preprocessing = ColumnTransformer(
        transformers=[
            ("numeric", "passthrough", NUMERIC_FEATURES),
            (
                "categorical",
                OrdinalEncoder(
                    handle_unknown="use_encoded_value",
                    unknown_value=-1,
                    encoded_missing_value=-1,
                    min_frequency=RARE_CATEGORY_MIN_FREQUENCY,
                ),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )

    # Categorical columns follow the numeric ones in the encoded array.
    first_categorical = len(NUMERIC_FEATURES)
    categorical_indices = list(
        range(first_categorical, first_categorical + len(CATEGORICAL_FEATURES))
    )

    regressor = HistGradientBoostingRegressor(
        categorical_features=categorical_indices,
        **MODEL_PARAMS,
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessing", preprocessing),
            ("regressor", regressor),
        ]
    )

    return TransformedTargetRegressor(
        regressor=pipeline,
        func=np.log1p,
        inverse_func=np.expm1,
    )


def evaluate(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    """Return MAE, RMSE and R2 on the original price scale."""
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "r2": float(r2_score(y_true, y_pred)),
    }


def dataset_md5() -> str:
    """DVC md5 of the dataset snapshot currently checked out, or 'unknown'."""
    dvc_file = DATA_PATH.with_name(DATA_PATH.name + ".dvc")
    if not dvc_file.exists():
        return "unknown"
    for line in dvc_file.read_text(encoding="utf-8").splitlines():
        line = line.strip().lstrip("- ")
        if line.startswith("md5:"):
            return line.split(":", 1)[1].strip()
    return "unknown"


def get_git_commit() -> str:
    """Return the current Git commit hash, or 'unknown'."""
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() or "unknown"


def main() -> None:
    """Train, evaluate, save locally, and track everything in MLflow."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    dagshub.init(
        repo_owner="Ali-Haj-Yousef",
        repo_name="used-car-price-prediction",
        mlflow=True,
    )
    mlflow.set_experiment(EXPERIMENT_NAME)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(DATA_PATH)
    print(f"Original dataset shape: {raw_df.shape}")

    df = clean_features(raw_df)
    print(f"Dataset after cleaning: {df.shape}")

    feature_columns = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    X = df[feature_columns]
    y = df[TARGET]

    # Split before fitting any transformer.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
    )

    dataset_version = os.getenv("DATASET_VERSION", "v2")

    with mlflow.start_run(run_name=RUN_NAME) as run:
        # 1. Parameters, tags, dataset.
        mlflow.log_params(
            {
                "model": MODEL_NAME,
                **MODEL_PARAMS,
                "rare_category_min_frequency": RARE_CATEGORY_MIN_FREQUENCY,
                "target_transform": "log1p",
                "test_size": TEST_SIZE,
                "dataset_version": dataset_version,
            }
        )
        mlflow.set_tags(
            {
                "git_commit": get_git_commit(),
                "dataset_version": dataset_version,
                "dvc_md5": dataset_md5(),
                "model_type": "baseline",
            }
        )
        mlflow.log_input(
            from_pandas(
                df,
                source=str(DATA_PATH),
                name="car_price_prediction",
                targets=TARGET,
            ),
            context="training",
        )
        mlflow.log_dict(
            {
                "numeric_features": NUMERIC_FEATURES,
                "categorical_features": CATEGORICAL_FEATURES,
            },
            "features.json",
        )

        # 2. Train (log transform is handled inside the model).
        print(f"\nTraining {MODEL_NAME}...")
        model = build_model()
        model.fit(X_train, y_train)

        # 3. Evaluate on the original price scale.
        train_pred = np.maximum(0, model.predict(X_train))
        test_pred = np.maximum(0, model.predict(X_test))

        test_metrics = evaluate(y_test, test_pred)
        train_metrics = evaluate(y_train, train_pred)

        mlflow.log_metrics(test_metrics)
        mlflow.log_metrics(
            {f"train_{name}": value for name, value in train_metrics.items()}
        )
        mlflow.log_metrics(
            {
                "rows_after_cleaning": len(df),
                "training_rows": len(X_train),
                "testing_rows": len(X_test),
            }
        )

        # 4. Save locally.
        metrics: dict[str, Any] = {
            "model": MODEL_NAME,
            "target_transform": "log1p",
            "rows_after_cleaning": int(len(df)),
            "training_rows": int(len(X_train)),
            "testing_rows": int(len(X_test)),
            **test_metrics,
            "cleaning_notes": [
                "Converted Levy to numeric; invalid values became NaN",
                "Parsed Mileage and removed its unit",
                "Extracted Engine volume and Turbo",
                "Converted numeric features to float64",
                "Removed rows with invalid or non-positive target values",
                "Original CSV was not modified",
            ],
        }

        model_path = MODEL_DIR / "preprocessed_model.joblib"
        joblib.dump(
            {
                "model": model,
                "feature_columns": feature_columns,
                "numeric_features": NUMERIC_FEATURES,
                "categorical_features": CATEGORICAL_FEATURES,
            },
            model_path,
        )

        metrics_path = RESULTS_DIR / "preprocessed_metrics.json"
        metrics_path.write_text(
            json.dumps(metrics, indent=4),
            encoding="utf-8",
        )
        mlflow.log_artifact(str(metrics_path))

        # 5. Log and register the model with its signature.
        size_mb = model_path.stat().st_size / 1e6
        print(f"Uploading model ({size_mb:.2f} MB) to MLflow...")
        signature = infer_signature(X_train, train_pred)
        mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path=MODEL_ARTIFACT_PATH,
            signature=signature,
            input_example=X_train.head(5),
            registered_model_name=REGISTERED_MODEL_NAME,
            # cloudpickle avoids the skops trusted-types check that
            # newer MLflow versions apply to sklearn models.
            serialization_format=mlflow.sklearn.SERIALIZATION_FORMAT_CLOUDPICKLE,
        )

        print(f"\nMLflow run ID: {run.info.run_id}")

    print("\nExperiment successfully logged to DagsHub!")
    print("\nEvaluation on the held-out test set:")
    print(f"MAE:  {test_metrics['mae']:.2f}")
    print(f"RMSE: {test_metrics['rmse']:.2f}")
    print(f"R2:   {test_metrics['r2']:.4f}")
    print(f"\nSaved model: {model_path}")
    print(f"Saved metrics: {metrics_path}")


if __name__ == "__main__":
    main()
