import pandas as pd

df = pd.read_csv("data/raw/car_price_prediction.csv")

# Inspect all records with very low prices
print("=== RECORDS WITH PRICE <= 10 ===")

low_prices = df[df["Price"] <= 10]

print(
    low_prices[
        [
            "ID",
            "Manufacturer",
            "Model",
            "Prod. year",
            "Price",
        ]
    ].to_string(index=False)
)

print(f"\nNumber of records: {len(low_prices)}")


# Inspect extremely high prices
print("\n=== RECORDS WITH PRICE >= 1,000,000 ===")

high_prices = df[df["Price"] >= 1_000_000]

print(
    high_prices[
        [
            "ID",
            "Manufacturer",
            "Model",
            "Prod. year",
            "Price",
        ]
    ].to_string(index=False)
)

print(f"\nNumber of records: {len(high_prices)}")
