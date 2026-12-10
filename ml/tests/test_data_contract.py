"""Data contract: valid releases pass, broken ones are rejected."""

import pandas as pd
import pytest
from data_contract import MIN_ROWS, REQUIRED_COLUMNS, validate

ROW = {
    "ID": 1, "Price": 13328, "Levy": "1399", "Manufacturer": "LEXUS", "Model": "RX 450",
    "Prod. year": 2010, "Category": "Jeep", "Leather interior": "Yes", "Fuel type": "Hybrid",
    "Engine volume": "3.5", "Mileage": "186005 km", "Cylinders": 6.0,
    "Gear box type": "Automatic", "Drive wheels": "4x4", "Doors": "04-May",
    "Wheel": "Left wheel", "Color": "Silver", "Airbags": 12,
}


def release(n=MIN_ROWS):
    df = pd.DataFrame([ROW] * n)
    df["ID"] = range(n)
    return df


def test_valid_release_passes():
    assert validate(release()) == []


def test_levy_dash_and_exact_duplicates_are_allowed():
    df = release()
    df.loc[0, "Levy"] = "-"
    df = pd.concat([df, df.iloc[[5]]])                         # exact duplicate row
    assert validate(df) == []


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda d: d.drop(columns=["Price"]), "missing columns"),
        (lambda d: d.head(10), "rows"),
        (lambda d: d.assign(Price=0), "invalid Price"),
        (lambda d: d.assign(Price="abc"), "invalid Price"),
        (lambda d: d.assign(Price=-5), "invalid Price"),
        (lambda d: d.assign(**{"Prod. year": 1850}), "Prod. year"),
        (lambda d: d.assign(Manufacturer=None), "missing required values"),
        (lambda d: d.assign(Airbags=-1), "invalid Airbags"),
        (lambda d: d.assign(Doors="5"), "unexpected Doors"),
        (lambda d: d.assign(ID=1, Price=range(1, len(d) + 1)), "different values"),
    ],
)
def test_broken_release_is_rejected(mutate, message):
    errors = validate(mutate(release()))
    assert any(message in e for e in errors), errors


def test_required_columns_cover_model_features():
    assert "Price" in REQUIRED_COLUMNS and "ID" in REQUIRED_COLUMNS
