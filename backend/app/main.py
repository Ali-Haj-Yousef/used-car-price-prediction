
import os
import re
from pathlib import Path
from typing import Any

import mlflow
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
import dagshub


# --------------------------------------------------
# Configuration
# --------------------------------------------------

REGISTERED_MODEL_NAME = "used-car-price-model"
MODEL_ALIAS = "champion"

TRACKING_URI = os.getenv(
    "MLFLOW_TRACKING_URI",
    "https://dagshub.com/Ali-Haj-Yousef/used-car-price-prediction.mlflow",
)

# Browser origins allowed to call the API (the React dev server by default).
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]


# --------------------------------------------------
# Expected model features
# --------------------------------------------------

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

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


# --------------------------------------------------
# Request schema
# --------------------------------------------------

class CarInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    levy: str | None = Field(default=None, alias="Levy")
    manufacturer: str = Field(alias="Manufacturer")
    model: str = Field(alias="Model")
    prod_year: int = Field(alias="Prod. year")
    category: str = Field(alias="Category")
    leather_interior: str = Field(alias="Leather interior")
    fuel_type: str = Field(alias="Fuel type")
    engine_volume: str = Field(alias="Engine volume")
    mileage: str = Field(alias="Mileage")
    cylinders: float = Field(alias="Cylinders")
    gearbox_type: str = Field(alias="Gear box type")
    drive_wheels: str = Field(alias="Drive wheels")
    doors: str = Field(alias="Doors")
    wheel: str = Field(alias="Wheel")
    color: str = Field(alias="Color")
    airbags: float = Field(alias="Airbags")


# --------------------------------------------------
# Feature preprocessing
# --------------------------------------------------

def prepare_features(car: CarInput) -> pd.DataFrame:
    """Apply the same feature transformations used during training."""

    raw = car.model_dump(by_alias=True)

    df = pd.DataFrame([raw])

    # Levy: invalid values become missing.
    df["Levy"] = pd.to_numeric(
        df["Levy"].replace("-", None),
        errors="coerce",
    )

    # Engine volume and Turbo.
    engine_text = df["Engine volume"].astype("string")

    df["Turbo"] = engine_text.str.contains(
        "turbo", case=False, na=False
    ).astype(int)

    df["Engine volume"] = pd.to_numeric(
        engine_text.str.extract(
            r"(\d+(?:\.\d+)?)",
            expand=False,
        ),
        errors="coerce",
    )

    # Mileage: remove units and other non-numeric characters.
    df["Mileage"] = pd.to_numeric(
        df["Mileage"]
        .astype("string")
        .str.replace(r"[^\d.]", "", regex=True),
        errors="coerce",
    )

    # Convert remaining numeric fields.
    for column in ["Prod. year", "Cylinders", "Airbags"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df[NUMERIC_FEATURES] = df[NUMERIC_FEATURES].astype("float64")

    return df[ALL_FEATURES]


# --------------------------------------------------
# Model loading
# --------------------------------------------------

app = FastAPI(
    title="Used Car Price Prediction API",
    description="Predict used car prices using the approved MLflow model.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

model = None
loaded_model_version = None


@app.on_event("startup")
def load_champion_model():
    """Load the model currently assigned the champion alias."""

    global model, loaded_model_version

    # In a container there is no browser for DagsHub's OAuth flow, so when a
    # token is provided we talk to the MLflow server directly instead.
    token = (os.getenv("DAGSHUB_USER_TOKEN") or os.getenv("MLFLOW_TRACKING_PASSWORD") or "").strip()
    if token and not token.startswith("paste-"):
        # DagsHub accepts the token as the username (password can be anything)
        # or a DagsHub username with the token as password.
        os.environ["MLFLOW_TRACKING_USERNAME"] = os.getenv("DAGSHUB_USERNAME", token)
        os.environ["MLFLOW_TRACKING_PASSWORD"] = token
        mlflow.set_tracking_uri(TRACKING_URI)
    else:
        dagshub.init(
            repo_owner="Ali-Haj-Yousef",
            repo_name="used-car-price-prediction",
            mlflow=True,
        )
    try:
        client = mlflow.MlflowClient()

        model_version = client.get_model_version_by_alias(
            REGISTERED_MODEL_NAME,
            MODEL_ALIAS,
        )

        loaded_model_version = model_version.version

        model = mlflow.pyfunc.load_model(
            f"models:/{REGISTERED_MODEL_NAME}/{loaded_model_version}"
        )

        print(
            f"Loaded {REGISTERED_MODEL_NAME} "
            f"version {loaded_model_version}"
        )

    except Exception as exc:
        raise RuntimeError(
            f"Could not load the champion model: {exc}"
        ) from exc


# --------------------------------------------------
# Endpoints
# --------------------------------------------------

@app.get("/health")
def health():
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Model is not ready.",
        )

    return {"status": "ready"}


@app.get("/model-info")
def model_info():
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Model is not ready.",
        )

    return {
        "model_name": REGISTERED_MODEL_NAME,
        "model_alias": MODEL_ALIAS,
        "model_version": loaded_model_version,
    }


@app.post("/predict")
def predict(car: CarInput):
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Model is not ready.",
        )

    try:
        features = prepare_features(car)
        prediction = float(model.predict(features)[0])

        return {
            "predicted_price": max(0.0, prediction),
            "currency": "USD",
            "model_name": REGISTERED_MODEL_NAME,
            "model_version": loaded_model_version,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Prediction failed: {exc}",
        ) from exc


# --------------------------------------------------
# Web frontend
# --------------------------------------------------

# The Docker image copies the built React app here. When the folder exists the
# UI is served from "/" on the same origin as the API; during local development
# it does not exist and the Vite dev server serves the UI instead. The API
# routes above are registered first, so they always take precedence.
FRONTEND_DIR = Path(
    os.getenv("FRONTEND_DIR", Path(__file__).resolve().parent.parent / "static")
)

if FRONTEND_DIR.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=FRONTEND_DIR, html=True),
        name="frontend",
    )
