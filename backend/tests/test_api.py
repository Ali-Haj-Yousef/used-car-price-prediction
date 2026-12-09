
import numpy as np
from fastapi.testclient import TestClient

import app.main as main
from app.main import app


class FakeModel:
    """A lightweight model used for API tests."""

    def predict(self, features):
        return np.array([11070.0])


client = TestClient(app)


def setup_function():
    """Provide a fake loaded model before each test."""
    main.model = FakeModel()
    main.loaded_model_version = "2"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_model_info():
    response = client.get("/model-info")

    assert response.status_code == 200
    assert response.json()["model_name"] == "used-car-price-model"
    assert response.json()["model_alias"] == "champion"
    assert response.json()["model_version"] == "2"
    assert "commit" in response.json()


def test_predict_valid_car():
    car = {
        "Levy": "1399",
        "Manufacturer": "LEXUS",
        "Model": "RX 450",
        "Prod. year": 2010,
        "Category": "Jeep",
        "Leather interior": "Yes",
        "Fuel type": "Hybrid",
        "Engine volume": "3.5",
        "Mileage": "186005 km",
        "Cylinders": 6,
        "Gear box type": "Automatic",
        "Drive wheels": "4x4",
        "Doors": "04-May",
        "Wheel": "Left wheel",
        "Color": "Silver",
        "Airbags": 12
    }

    response = client.post("/predict", json=car)

    assert response.status_code == 200

    result = response.json()
    assert result["predicted_price"] == 11070.0
    assert result["currency"] == "USD"
    assert result["model_version"] == "2"


def test_predict_rejects_missing_required_field():
    car = {
        "Manufacturer": "LEXUS",
        "Model": "RX 450"
    }

    response = client.post("/predict", json=car)

    assert response.status_code == 422


def test_predict_rejects_unexpected_field():
    car = {
        "unexpected_field": "invalid"
    }

    response = client.post("/predict", json=car)

    assert response.status_code == 422


def test_health_returns_503_when_model_is_not_loaded():
    main.model = None

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "Model is not ready."


def test_predict_returns_503_when_model_is_not_loaded():
    main.model = None

    car = {
        "Levy": "1399",
        "Manufacturer": "LEXUS",
        "Model": "RX 450",
        "Prod. year": 2010,
        "Category": "Jeep",
        "Leather interior": "Yes",
        "Fuel type": "Hybrid",
        "Engine volume": "3.5",
        "Mileage": "186005 km",
        "Cylinders": 6,
        "Gear box type": "Automatic",
        "Drive wheels": "4x4",
        "Doors": "04-May",
        "Wheel": "Left wheel",
        "Color": "Silver",
        "Airbags": 12
    }

    response = client.post("/predict", json=car)

    assert response.status_code == 503
    assert response.json()["detail"] == "Model is not ready."
