"""End-to-end continuous-training runs against an in-memory fake registry."""

import contextlib
import sys
import types

import continuous_training as ct
import numpy as np
import pandas as pd
import promotion
import pytest
import registry
from promotion import Gates

MAKES = ["TOYOTA", "HYUNDAI", "BMW", "LEXUS"]


def synthetic_release(n=1_500, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    year = rng.integers(2000, 2020, n)
    mileage = rng.integers(0, 300_000, n)
    make = rng.choice(MAKES, n)
    price = 3_000 + (year - 2000) * 900 - mileage * 0.01 + np.where(make == "BMW", 4_000, 0)
    return pd.DataFrame({
        "ID": np.arange(10_000, 10_000 + n), "Price": price.round().clip(500).astype(int),
        "Levy": rng.choice(["-", "500", "900"], n), "Manufacturer": make,
        "Model": rng.choice(["A", "B", "C"], n), "Prod. year": year,
        "Category": rng.choice(["Sedan", "Jeep"], n), "Leather interior": rng.choice(["Yes", "No"], n),
        "Fuel type": rng.choice(["Petrol", "Diesel"], n), "Engine volume": rng.choice(["2.0", "2.5 Turbo"], n),
        "Mileage": [f"{m} km" for m in mileage], "Cylinders": 4.0,
        "Gear box type": "Automatic", "Drive wheels": "Front", "Doors": "04-May",
        "Wheel": "Left wheel", "Color": "Black", "Airbags": rng.integers(0, 12, n),
    })


class FakeVersion:
    def __init__(self, version, tags):
        self.version, self.tags = version, tags


class FakeRegistry:
    """Stands in for the MLflow tracking server and model registry."""

    def __init__(self):
        self.models, self.versions, self.alias, self.runs = {}, {}, None, []

    # --- client API used by the code under test -------------------------
    def get_model_version_by_alias(self, name, alias):
        if self.alias is None:
            raise registry.MlflowException("no alias")
        return self.versions[self.alias]

    def set_model_version_tag(self, name, version, key, value):
        self.versions[version].tags[key] = value

    def set_registered_model_alias(self, name, alias, version):
        self.alias = str(version)

    # --- module-level mlflow functions ----------------------------------
    @contextlib.contextmanager
    def start_run(self, run_name):
        run = types.SimpleNamespace(info=types.SimpleNamespace(run_id=f"run{len(self.runs)}"),
                                    name=run_name, tags={})
        self.runs.append(run)
        yield run

    def set_tags(self, tags):
        self.runs[-1].tags.update(tags)

    def log_model(self, sk_model, **kwargs):
        self.models[self.runs[-1].info.run_id] = sk_model

    def register_model(self, uri, name):
        run_id = uri.split("/")[1]
        version = str(len(self.versions) + 1)
        self.versions[version] = FakeVersion(version, {})
        self.models[f"v{version}"] = self.models[run_id]
        return types.SimpleNamespace(version=version)

    def load_model(self, uri):
        return self.models[f"v{uri.rsplit('/', 1)[1]}"]


@pytest.fixture
def env(tmp_path, monkeypatch):
    fake = FakeRegistry()
    data = tmp_path / "car_price_prediction.csv"
    synthetic_release().to_csv(data, index=False)
    noop = lambda *a, **k: None  # noqa: E731
    monkeypatch.setattr(ct, "DATA_PATH", data)
    monkeypatch.setattr(ct, "dataset_md5", lambda path: "abc123")
    monkeypatch.setattr(ct, "get_git_commit", lambda: "deadbeef")
    monkeypatch.setattr(ct, "from_pandas", noop)
    monkeypatch.setattr(ct, "infer_signature", noop)
    monkeypatch.setattr(registry, "configure", lambda: fake)
    for name in ["start_run", "set_tags", "register_model"]:
        monkeypatch.setattr(ct.mlflow, name, getattr(fake, name), raising=False)
    for name in ["log_params", "log_metrics", "log_metric", "log_input", "log_dict"]:
        monkeypatch.setattr(ct.mlflow, name, noop, raising=False)
    monkeypatch.setattr(ct.mlflow.sklearn, "log_model", fake.log_model, raising=False)
    monkeypatch.setattr(ct.mlflow.pyfunc, "load_model", fake.load_model, raising=False)
    outputs = {}
    monkeypatch.setattr(registry, "write_outputs", lambda **kw: outputs.update(kw))
    monkeypatch.setattr(registry, "write_summary", noop)

    def run(*args):
        outputs.clear()
        monkeypatch.setattr(sys, "argv", ["ct", *args])
        return ct.main(), dict(outputs)

    return fake, data, run


def test_first_release_promotes_a_baseline(env):
    fake, _, run = env
    code, out = run("--dataset-version", "data-v1")
    assert code == 0
    assert out["outcome"] == "promoted" and out["champion_version"] == "1"
    assert fake.alias == "1"
    tags = fake.versions["1"].tags
    assert tags["approved"] == "true" and tags["ct_dataset_version"] == "data-v1"
    assert tags["ct_dvc_md5"] == "abc123" and tags["ct_split"] == ct.SPLIT_RULE


def test_same_data_again_keeps_the_champion_without_training(env):
    fake, _, run = env
    run("--dataset-version", "data-v1")
    code, out = run("--dataset-version", "data-v1")
    assert code == 0 and out["outcome"] == "retained" and fake.alias == "1"
    assert "no retraining" in out["reason"]
    assert len(fake.versions) == 1


def test_forced_retrain_without_enough_improvement_is_rejected(env, monkeypatch):
    fake, _, run = env
    run("--dataset-version", "data-v1")
    strict = Gates(min_relative_improvement=0.5)            # demand a 50% improvement
    monkeypatch.setattr(ct, "should_promote", lambda c, ch: promotion.should_promote(c, ch, strict))
    code, out = run("--dataset-version", "data-v1", "--force-retrain")
    assert code == 0 and out["outcome"] == "rejected"
    assert fake.alias == "1" and len(fake.versions) == 1      # nothing registered
    assert out["previous_version"] == "1"


def test_new_dataset_version_triggers_training_and_records_previous(env):
    fake, _, run = env
    run("--dataset-version", "data-v1")
    code, out = run("--dataset-version", "data-v2")
    assert code == 0 and out["outcome"] in {"promoted", "rejected"}
    assert out["previous_version"] == "1"
    assert fake.runs[-1].tags["retrain_decision"] == "train"


def test_invalid_release_stops_before_the_registry(env):
    fake, data, run = env
    broken = synthetic_release()
    broken.loc[:10, "Price"] = -1
    broken.to_csv(data, index=False)
    code, out = run("--dataset-version", "data-v3")
    assert code == 1 and out["outcome"] == "invalid"
    assert fake.runs == [] and fake.alias is None


def test_candidates_use_the_team_model_unchanged(env):
    fake, _, run = env
    run("--dataset-version", "data-v1")
    candidate = fake.models["v1"]
    expected = ct.build_model()
    assert candidate.regressor.get_params()["regressor"].get_params() == \
        expected.regressor.get_params()["regressor"].get_params()
