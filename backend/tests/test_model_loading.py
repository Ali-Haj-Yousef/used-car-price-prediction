"""How the service picks and loads its model at startup."""

# Import the real submodule first: mlflow exposes `mlflow.pyfunc` as a lazy
# placeholder that is swapped out on first use, which would discard a patch.
import mlflow.pyfunc  # noqa: F401
import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app


class FakeVersion:
    def __init__(self, version):
        self.version = version


class FakeRegistry:
    """A registry with versions 1-3 where only version 2 is the champion."""

    def __init__(self, aliases=None):
        self.aliases = aliases if aliases is not None else {"champion": "2"}
        self.versions = ["1", "2", "3"]  # 3 is a newer, unapproved candidate

    def get_model_version_by_alias(self, name, alias):
        assert name == "used-car-price-model"
        if alias not in self.aliases:
            raise LookupError(f"alias {alias} not found")
        return FakeVersion(self.aliases[alias])


@pytest.fixture
def registry(monkeypatch):
    """Patch MLflow so loading uses a fake registry and records the URI."""
    loaded = []
    fake = FakeRegistry()
    monkeypatch.delenv("MODEL_SOURCE", raising=False)
    monkeypatch.setattr(main, "configure_registry_auth", lambda: None)
    monkeypatch.setattr(main.mlflow, "MlflowClient", lambda *args, **kwargs: fake, raising=False)
    monkeypatch.setattr(main.mlflow.pyfunc, "load_model", lambda uri, *args, **kwargs: loaded.append(uri) or f"model@{uri}")
    return fake, loaded


def test_loads_champion_not_newest_version(registry):
    fake, loaded = registry
    model, version = main.load_model_from_source()
    assert version == "2"
    assert loaded == ["models:/used-car-price-model/2"]
    assert max(fake.versions) == "3"  # a newer candidate exists but is ignored


def test_follows_alias_after_promotion_and_rollback(registry):
    fake, loaded = registry
    fake.aliases["champion"] = "3"  # promotion
    assert main.load_model_from_source()[1] == "3"
    fake.aliases["champion"] = "1"  # rollback
    assert main.load_model_from_source()[1] == "1"
    assert loaded == ["models:/used-car-price-model/3", "models:/used-car-price-model/1"]


def test_missing_champion_alias_fails_startup(registry, monkeypatch):
    fake, loaded = registry
    fake.aliases.clear()
    monkeypatch.setattr(main, "model", None)
    with pytest.raises(RuntimeError, match="Could not load the champion model"):
        main.load_champion_model()
    assert loaded == []
    assert main.model is None


def test_local_source_uses_path_and_reported_version(monkeypatch):
    loaded = []
    monkeypatch.setenv("MODEL_SOURCE", "local")
    monkeypatch.setenv("MODEL_PATH", "/models/test")
    monkeypatch.setenv("MODEL_VERSION", "ci-test")
    monkeypatch.setattr(main.mlflow.pyfunc, "load_model", lambda uri, *args, **kwargs: loaded.append(uri) or "m")
    assert main.load_model_from_source() == ("m", "ci-test")
    assert loaded == ["/models/test"]


@pytest.mark.parametrize("env", [
    {"MODEL_SOURCE": "local"},                 # no MODEL_PATH
    {"MODEL_SOURCE": "local", "MODEL_PATH": " "},
    {"MODEL_SOURCE": "somewhere-else"},
])
def test_bad_model_source_config_is_rejected(monkeypatch, env):
    monkeypatch.delenv("MODEL_PATH", raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    with pytest.raises(RuntimeError):
        main.load_model_from_source()


def test_not_ready_until_model_loaded(monkeypatch):
    monkeypatch.setattr(main, "model", None)
    client = TestClient(app)
    assert client.get("/health").status_code == 503
    assert client.get("/model-info").status_code == 503
    assert client.post("/predict", json={}).status_code in (422, 503)
