"""Data contract for a dataset release, checked before any training.

A release that breaks the contract stops the continuous-training run before
anything in the model registry or production changes.
"""

from datetime import date
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = [
    "ID", "Price", "Levy", "Manufacturer", "Model", "Prod. year", "Category",
    "Leather interior", "Fuel type", "Engine volume", "Mileage", "Cylinders",
    "Gear box type", "Drive wheels", "Doors", "Wheel", "Color", "Airbags",
]
# Columns that must have a value in every row ("Levy" may be "-").
NON_NULL_COLUMNS = [c for c in REQUIRED_COLUMNS if c != "Levy"]

ALLOWED_VALUES = {
    "Leather interior": {"Yes", "No"},
    "Wheel": {"Left wheel", "Right-hand drive"},
    "Doors": {"02-Mar", "04-May", ">5"},
}

MIN_ROWS = 1_000
MIN_YEAR = 1900
MAX_PRICE = 100_000_000  # USD; guards against unit or parsing errors


def validate(df: pd.DataFrame) -> list[str]:
    """Return a list of contract violations (empty when the data is valid)."""
    errors: list[str] = []

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return [f"missing columns: {missing}"]

    if len(df) < MIN_ROWS:
        errors.append(f"only {len(df)} rows; at least {MIN_ROWS} required")

    nulls = {c: int(n) for c, n in df[NON_NULL_COLUMNS].isna().sum().items() if n}
    if nulls:
        errors.append(f"missing required values: {nulls}")

    # Label validity: every price is a positive number in a sane range.
    price = pd.to_numeric(df["Price"], errors="coerce")
    bad_price = int((price.isna() | (price <= 0) | (price > MAX_PRICE)).sum())
    if bad_price:
        errors.append(f"{bad_price} rows with an invalid Price label")

    year = pd.to_numeric(df["Prod. year"], errors="coerce")
    max_year = date.today().year + 1
    bad_year = int((year.isna() | (year < MIN_YEAR) | (year > max_year)).sum())
    if bad_year:
        errors.append(f"{bad_year} rows with Prod. year outside {MIN_YEAR}-{max_year}")

    for column in ["Cylinders", "Airbags"]:
        values = pd.to_numeric(df[column], errors="coerce")
        bad = int((values.isna() | (values < 0)).sum())
        if bad:
            errors.append(f"{bad} rows with an invalid {column}")

    for column, allowed in ALLOWED_VALUES.items():
        unexpected = sorted(set(df[column].dropna().astype(str)) - allowed)
        if unexpected:
            errors.append(f"unexpected {column} values: {unexpected[:5]}")

    # A repeated ID must be an exact duplicate row, never a conflicting record.
    dupes = df[df["ID"].duplicated(keep=False)]
    if not dupes.empty and dupes.drop_duplicates().ID.duplicated().any():
        errors.append("the same ID appears with different values")

    return errors


def dataset_md5(data_path: Path) -> str:
    """DVC md5 of the snapshot checked out next to ``data_path``, or 'unknown'."""
    dvc_file = data_path.with_name(data_path.name + ".dvc")
    if not dvc_file.exists():
        return "unknown"
    for line in dvc_file.read_text(encoding="utf-8").splitlines():
        line = line.strip().lstrip("- ")
        if line.startswith("md5:"):
            return line.split(":", 1)[1].strip()
    return "unknown"
