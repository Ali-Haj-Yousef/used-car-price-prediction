"""Build a versioned snapshot of the car price dataset for DVC.

The snapshot is written to data/versioned/car_price_prediction.csv, which is
tracked by DVC. Each version is committed and tagged in Git (data-v1, data-v2).

    v1  The original Kaggle CSV, byte-for-byte as shipped in the downloaded zip.
    v2  v1 with exact duplicate rows and invalid price labels removed.

Both versions are rebuilt from the original zip, so running this script gives
the same file every time, whatever version is currently in the working copy.

Usage (from the repository root):
    python ml/data/make_dataset.py --version v1
    python ml/data/make_dataset.py --version v2
"""

import argparse
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd

ZIP_PATH = Path("data/raw/car-price-prediction-challenge.zip")
ZIP_MEMBER = "car_price_prediction.csv"
OUTPUT_PATH = Path("data/versioned/car_price_prediction.csv")

# Prices at or below this value (in the dataset's currency) are not real sale
# prices: they are placeholder or data-entry errors, so v2 treats them as
# invalid labels. High prices are NOT filtered: an expensive car is a valid
# observation, not a data-quality problem.
MAX_INVALID_PRICE = 10


def read_original_bytes() -> bytes:
    with zipfile.ZipFile(ZIP_PATH) as archive:
        return archive.read(ZIP_MEMBER)


def build_v1() -> bytes:
    return read_original_bytes()


def build_v2() -> bytes:
    # Read every column as text so the kept rows are written back unchanged.
    df = pd.read_csv(
        io.BytesIO(read_original_bytes()), dtype=str, keep_default_na=False
    )
    rows_before = len(df)

    df = df.drop_duplicates()
    duplicates_removed = rows_before - len(df)

    price = pd.to_numeric(df["Price"], errors="coerce")
    invalid_price = price.isna() | (price <= MAX_INVALID_PRICE)
    invalid_price_removed = int(invalid_price.sum())
    df = df[~invalid_price]

    print(f"Rows in v1:                    {rows_before}")
    print(f"Exact duplicate rows removed:  {duplicates_removed}")
    print(f"Invalid price rows removed:    {invalid_price_removed} "
          f"(Price <= {MAX_INVALID_PRICE})")
    print(f"Rows in v2:                    {len(df)}")

    buffer = io.StringIO()
    df.to_csv(buffer, index=False, lineterminator="\n")
    return buffer.getvalue().encode("utf-8")


BUILDERS = {"v1": build_v1, "v2": build_v2}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", required=True, choices=sorted(BUILDERS))
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()

    if not ZIP_PATH.exists():
        print(f"ERROR: source archive not found: {ZIP_PATH}", file=sys.stderr)
        print(
            "Download car-price-prediction-challenge.zip from "
            "https://www.kaggle.com/datasets/deepcontractor/car-price-prediction-challenge "
            "into data/raw/ (raw data is not stored in Git), or use `dvc pull`.",
            file=sys.stderr,
        )
        return 1

    content = BUILDERS[args.version]()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(content)

    df = pd.read_csv(args.output)
    print(f"Wrote {args.version} to {args.output}")
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} columns")
    print(f"Size:  {len(content)} bytes")
    print(f"MD5:   {hashlib.md5(content).hexdigest()}  (should match 'md5' in the .dvc file)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
