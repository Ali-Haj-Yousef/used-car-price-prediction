import pandas as pd


RAW_PATH = "data/raw/car_price_prediction.csv"
OUTPUT_PATH = "data/processed/cleaned_cars.csv"


def prepare_data():
    df = pd.read_csv(RAW_PATH)

    initial_rows = len(df)

    # 1. Remove exact duplicate rows
    df = df.drop_duplicates()

    duplicates_removed = initial_rows - len(df)

    # 2. Remove suspicious target values
    df = df[
        (df["Price"] > 10)
        & (df["Price"] < 1_000_000)
    ].copy()

    # 3. Remove ID from model features later.
    # Keep it here for traceability.

    # 4. Convert missing Levy values
    df["Levy"] = df["Levy"].replace("-", pd.NA)

    # 5. Extract numeric engine volume
    df["Turbo"] = (
        df["Engine volume"]
        .str.contains("Turbo", case=False, na=False)
        .astype(int)
    )

    df["Engine volume"] = pd.to_numeric(
        df["Engine volume"].str.extract(r"(\d+\.?\d*)")[0],
        errors="coerce",
    )

    # 6. Extract numeric mileage
    df["Mileage"] = pd.to_numeric(
        df["Mileage"].str.replace(" km", "", regex=False),
        errors="coerce",
    )

    # 7. Save cleaned data
    import os

    os.makedirs("data/processed", exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)

    print("=== DATA PREPARATION SUMMARY ===")
    print(f"Initial rows: {initial_rows}")
    print(f"Duplicates removed: {duplicates_removed}")
    print(f"Remaining rows: {len(df)}")
    print(f"Columns: {len(df.columns)}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    prepare_data()
