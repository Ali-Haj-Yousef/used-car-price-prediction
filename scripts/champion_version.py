"""Print the registry version that currently holds the champion alias.

Used by the staging and deploy workflows to know which model version the
running app must report. Needs DAGSHUB_USER_TOKEN in the environment.

    python scripts/champion_version.py
"""

import os
import sys

from mlflow import MlflowClient

MODEL_NAME = "used-car-price-model"
ALIAS = "champion"
TRACKING_URI = os.getenv(
    "MLFLOW_TRACKING_URI",
    "https://dagshub.com/Ali-Haj-Yousef/used-car-price-prediction.mlflow",
)


def main() -> None:
    token = os.getenv("DAGSHUB_USER_TOKEN", "").strip()
    if not token:
        sys.exit("DAGSHUB_USER_TOKEN is not set")
    os.environ["MLFLOW_TRACKING_USERNAME"] = os.getenv("DAGSHUB_USERNAME", token)
    os.environ["MLFLOW_TRACKING_PASSWORD"] = token

    client = MlflowClient(tracking_uri=TRACKING_URI, registry_uri=TRACKING_URI)
    print(client.get_model_version_by_alias(MODEL_NAME, ALIAS).version)


if __name__ == "__main__":
    main()
