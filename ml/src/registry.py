"""Shared MLflow registry helpers for continuous training and rollback."""

import os

import mlflow
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException
from promotion import Champion
from splits import SPLIT_RULE

# Production model by default. CT_MODEL_NAME selects a separate model (for
# example "used-car-price-model-staging") for controlled demonstrations that
# must not touch the production champion.
PRODUCTION_MODEL_NAME = "used-car-price-model"
MODEL_NAME = os.getenv("CT_MODEL_NAME", "").strip() or PRODUCTION_MODEL_NAME
ALIAS = "champion"
EXPERIMENT = "Used_Car_Price_Prediction"
TRACKING_URI = os.getenv(
    "MLFLOW_TRACKING_URI",
    "https://dagshub.com/Ali-Haj-Yousef/used-car-price-prediction.mlflow",
)


def configure() -> MlflowClient:
    """Authenticate to the shared DagsHub registry with DAGSHUB_USER_TOKEN."""
    token = os.getenv("DAGSHUB_USER_TOKEN", "").strip()
    if not token:
        raise SystemExit("DAGSHUB_USER_TOKEN is not set")
    os.environ["MLFLOW_TRACKING_USERNAME"] = os.getenv("DAGSHUB_USERNAME", token)
    os.environ["MLFLOW_TRACKING_PASSWORD"] = token
    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_registry_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT)
    return MlflowClient()


def get_champion(client: MlflowClient) -> Champion | None:
    """Current champion, or None when no version holds the alias."""
    try:
        version = client.get_model_version_by_alias(MODEL_NAME, ALIAS)
    except MlflowException:
        return None
    tags = version.tags or {}
    recorded = tags.get("ct_eval_mae")
    return Champion(
        version=str(version.version),
        dataset_version=tags.get("ct_dataset_version"),
        recorded_mae=float(recorded) if recorded else None,
        comparable=tags.get("ct_split") == SPLIT_RULE,
    )


def write_outputs(**values) -> None:
    """Expose values to later GitHub Actions steps (no-op elsewhere)."""
    path = os.getenv("GITHUB_OUTPUT")
    for key, value in values.items():
        print(f"{key}={value}")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            for key, value in values.items():
                fh.write(f"{key}={str(value).replace(chr(10), ' ')}\n")


def write_summary(markdown: str) -> None:
    path = os.getenv("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(markdown + "\n")
