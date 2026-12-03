
import pandas as pd

df = pd.read_csv("data/raw/car_price_prediction.csv")

# 1. Investigate repeated IDs
print("=== REPEATED IDs ===")

repeated_ids = df[df["ID"].duplicated(keep=False)]

print("Rows with repeated IDs:", len(repeated_ids))
print("Number of repeated IDs:", repeated_ids["ID"].nunique())

if not repeated_ids.empty:
    print("\nRepeated ID records:")
    print(
        repeated_ids.sort_values("ID").to_string(index=False)
    )

# 2. Investigate extreme prices
print("\n=== PRICES ABOVE 100,000 ===")

expensive = df[df["Price"] > 100000].sort_values(
    "Price", ascending=False
)

print("Number of records:", len(expensive))

print(
    expensive[
        ["ID", "Manufacturer", "Model", "Prod. year",
         "Engine volume", "Mileage", "Price"]
    ].head(20).to_string(index=False)
)

# 3. Investigate the lowest prices
print("\n=== PRICES BELOW 100 ===")

cheap = df[df["Price"] < 100]

print("Number of records:", len(cheap))

print(
    cheap[
        ["ID", "Manufacturer", "Model", "Prod. year", "Price"]
    ].to_string(index=False)
)
