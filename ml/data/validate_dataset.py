"""Validate a car price dataset snapshot against the data contract.

Exits with code 0 when every check passes and 1 when any check fails, so the
continuous-training workflow can stop before training on bad data.

Usage (from the repository root):
    python ml/data/validate_dataset.py
    python ml/data/validate_dataset.py --path data/versioned/car_price_prediction.csv
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

DEFAULT_PATH = Path("data/versioned/car_price_prediction.csv")
MIN_ROWS = 1_000

EXPECTED_COLUMNS = [
    "ID", "Price", "Levy", "Manufacturer", "Model", "Prod. year", "Category",
    "Leather interior", "Fuel type", "Engine volume", "Mileage", "Cylinders",
    "Gear box type", "Drive wheels", "Doors", "Wheel", "Color", "Airbags",
]

# Text columns with a fixed format: column -> regular expression.
PATTERNS = {
    "Levy": r"^(-|\d+)$",                       # "-" means no levy recorded
    "Engine volume": r"^\d+(\.\d+)?( Turbo)?$",
    "Mileage": r"^\d+ km$",
}

# Categorical columns with a closed set of allowed values.
ALLOWED_VALUES = {
    "Leather interior": {"Yes", "No"},
    "Gear box type": {"Automatic", "Tiptronic", "Variator", "Manual"},
    "Drive wheels": {"4x4", "Front", "Rear"},
    "Doors": {"04-May", "02-Mar", ">5"},
    "Wheel": {"Left wheel", "Right-hand drive"},
    "Fuel type": {"Hybrid", "Petrol", "Diesel", "CNG", "Plug-in Hybrid",
                  "LPG", "Hydrogen"},
}

# Numeric columns: column -> (minimum, maximum), both inclusive.
RANGES = {
    "Price": (1, None),
    "Prod. year": (1900, 2026),
    "Cylinders": (1, 16),
    "Airbags": (0, 16),
}


class Report:
    def __init__(self):
        self.failures = 0

    def check(self, ok: bool, message: str) -> None:
        print(f"[{'PASS' if ok else 'FAIL'}] {message}")
        if not ok:
            self.failures += 1

    @staticmethod
    def info(message: str) -> None:
        print(f"[INFO] {message}")


def validate(path: Path) -> int:
    report = Report()

    report.check(path.exists(), f"file exists: {path}")
    if not path.exists():
        return 1
    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
    except Exception as exc:  # noqa: BLE001 - any read error fails the contract
        report.check(False, f"file is readable as CSV ({exc})")
        return 1
    report.check(True, "file is readable as CSV")

    report.check(list(df.columns) == EXPECTED_COLUMNS,
                 f"columns match the contract ({len(EXPECTED_COLUMNS)} expected, "
                 f"{len(df.columns)} found)")
    if list(df.columns) != EXPECTED_COLUMNS:
        missing = sorted(set(EXPECTED_COLUMNS) - set(df.columns))
        extra = sorted(set(df.columns) - set(EXPECTED_COLUMNS))
        report.info(f"missing: {missing}  extra: {extra}")
        return 1

    report.check(len(df) >= MIN_ROWS, f"at least {MIN_ROWS} rows ({len(df)} found)")

    empty = (df.apply(lambda col: col.str.strip()) == "").sum()
    empty = empty[empty > 0]
    report.check(empty.empty, "no empty values in required columns"
                 + ("" if empty.empty else f" {empty.to_dict()}"))

    for column, (low, high) in RANGES.items():
        values = pd.to_numeric(df[column], errors="coerce")
        not_numeric = int(values.isna().sum())
        out_of_range = int((values < low).sum())
        if high is not None:
            out_of_range += int((values > high).sum())
        report.check(not_numeric == 0 and out_of_range == 0,
                     f"{column} is numeric and within [{low}, {high or 'no max'}] "
                     f"(non-numeric: {not_numeric}, out of range: {out_of_range})")

    for column, pattern in PATTERNS.items():
        bad = int((~df[column].str.match(pattern)).sum())
        report.check(bad == 0, f"{column} matches format {pattern!r} ({bad} bad)")

    for column, allowed in ALLOWED_VALUES.items():
        unknown = sorted(set(df[column]) - allowed)
        report.check(not unknown, f"{column} has only known values"
                     + ("" if not unknown else f" (unknown: {unknown})"))

    # Data-quality indicators: reported, not failed, because v1 is kept unchanged.
    price = pd.to_numeric(df["Price"], errors="coerce")
    report.info(f"exact duplicate rows: {int(df.duplicated().sum())}")
    report.info(f"rows duplicated apart from ID: "
                f"{int(df.drop(columns=['ID']).duplicated().sum())}")
    report.info(f"rows with Price <= 10: {int((price <= 10).sum())}")
    report.info(f"shape: {df.shape[0]} rows x {df.shape[1]} columns")

    print(f"\n{'VALID' if report.failures == 0 else 'INVALID'}: "
          f"{report.failures} check(s) failed")
    return 0 if report.failures == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--path", type=Path, default=DEFAULT_PATH)
    return validate(parser.parse_args().path)


if __name__ == "__main__":
    sys.exit(main())
