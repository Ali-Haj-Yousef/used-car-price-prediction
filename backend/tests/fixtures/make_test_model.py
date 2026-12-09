"""Build a tiny MLflow model for CI smoke tests.

The model has the same input columns as the production pipeline (the
output of app.main.prepare_features) but is trained on synthetic rows, so
CI can start the container without DagsHub credentials.

Usage (CI runs it inside the built image so library versions match):
    python make_test_model.py <output_dir>
"""

import sys

import mlflow.sklearn
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

NUMERIC = ["Levy", "Prod. year", "Engine volume", "Mileage", "Cylinders", "Airbags", "Turbo"]
CATEGORICAL = [
    "Manufacturer", "Model", "Category", "Leather interior", "Fuel type",
    "Gear box type", "Drive wheels", "Doors", "Wheel", "Color",
]
CHOICES = {
    "Manufacturer": ["TOYOTA", "HYUNDAI", "BMW"],
    "Model": ["Camry", "Sonata", "X5"],
    "Category": ["Sedan", "Jeep", "Hatchback"],
    "Leather interior": ["Yes", "No"],
    "Fuel type": ["Petrol", "Diesel", "Hybrid"],
    "Gear box type": ["Automatic", "Manual"],
    "Drive wheels": ["Front", "Rear", "4x4"],
    "Doors": ["04-May", "02-Mar", ">5"],
    "Wheel": ["Left wheel", "Right-hand drive"],
    "Color": ["Black", "White", "Silver"],
}


def synthetic_rows(n: int = 300, seed: int = 0) -> tuple[pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(seed)
    data = {
        "Levy": rng.choice([np.nan, 500.0, 1000.0], n),
        "Prod. year": rng.integers(1995, 2024, n).astype(float),
        "Engine volume": rng.choice([1.6, 2.0, 2.5, 3.5], n),
        "Mileage": rng.integers(0, 300_000, n).astype(float),
        "Cylinders": rng.choice([4.0, 6.0, 8.0], n),
        "Airbags": rng.integers(0, 13, n).astype(float),
        "Turbo": rng.integers(0, 2, n).astype(float),
    }
    for col, values in CHOICES.items():
        data[col] = rng.choice(values, n)
    X = pd.DataFrame(data)[NUMERIC + CATEGORICAL]
    y = 2_000 + (X["Prod. year"] - 1995) * 600 - X["Mileage"] * 0.02
    return X, y.clip(lower=500).to_numpy()


def build(output_dir: str) -> None:
    X, y = synthetic_rows()
    pipeline = Pipeline([
        ("prep", ColumnTransformer([
            ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CATEGORICAL),
            ("num", "passthrough", NUMERIC),
        ])),
        ("model", HistGradientBoostingRegressor(max_iter=20, random_state=0)),
    ])
    pipeline.fit(X, y)
    mlflow.sklearn.save_model(pipeline, output_dir)
    print(f"Saved CI test model to {output_dir}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: make_test_model.py <output_dir>")
    build(sys.argv[1])
