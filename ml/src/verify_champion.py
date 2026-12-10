"""Load the current champion from the registry and make real predictions.

    python ml/src/verify_champion.py --expected-version 3

Used after a promotion or rollback of the staging model, which the live web
app does not serve: it proves the alias resolves to the expected version and
that this version loads and returns sensible prices.
"""

import argparse
import math
import sys

import mlflow
import mlflow.pyfunc
import pandas as pd
import registry
from train_model import CATEGORICAL_FEATURES, NUMERIC_FEATURES, clean_features

# Raw rows in the dataset's format (the same cars as SAMPLE_INPUTS.md).
SAMPLE_CARS = [
    {"Price": 1, "Levy": "1399", "Manufacturer": "LEXUS", "Model": "RX 450", "Prod. year": 2010,
     "Category": "Jeep", "Leather interior": "Yes", "Fuel type": "Hybrid", "Engine volume": "3.5",
     "Mileage": "186005 km", "Cylinders": 6.0, "Gear box type": "Automatic", "Drive wheels": "4x4",
     "Doors": "04-May", "Wheel": "Left wheel", "Color": "Silver", "Airbags": 12},
    {"Price": 1, "Levy": "-", "Manufacturer": "HYUNDAI", "Model": "Sonata", "Prod. year": 2015,
     "Category": "Sedan", "Leather interior": "Yes", "Fuel type": "Petrol", "Engine volume": "2.0 Turbo",
     "Mileage": "95000 km", "Cylinders": 4.0, "Gear box type": "Automatic", "Drive wheels": "Front",
     "Doors": "04-May", "Wheel": "Left wheel", "Color": "White", "Airbags": 10},
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--expected-version", required=True)
    args = parser.parse_args()

    client = registry.configure()
    champion = registry.get_champion(client)
    if champion is None or champion.version != str(args.expected_version):
        found = champion.version if champion else "none"
        print(f"FAILED: {registry.ALIAS} of {registry.MODEL_NAME} is v{found}, "
              f"expected v{args.expected_version}")
        return 1

    model = mlflow.pyfunc.load_model(f"models:/{registry.MODEL_NAME}@{registry.ALIAS}")
    features = clean_features(pd.DataFrame(SAMPLE_CARS))[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    prices = [float(p) for p in model.predict(features)]
    for car, price in zip(SAMPLE_CARS, prices):
        print(f"  {car['Prod. year']} {car['Manufacturer']} {car['Model']}: {price:,.0f} USD")
    if not all(math.isfinite(p) and p > 0 for p in prices):
        print("FAILED: the model returned an invalid price")
        return 1

    print(f"Verified: {registry.MODEL_NAME}@{registry.ALIAS} is v{champion.version} "
          "and returns valid predictions.")
    registry.write_summary(
        f"Verified **{registry.MODEL_NAME}** v{champion.version} with live predictions: "
        + ", ".join(f"{p:,.0f} USD" for p in prices)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
