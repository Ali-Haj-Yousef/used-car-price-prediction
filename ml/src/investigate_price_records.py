
import pandas as pd

df = pd.read_csv("data/raw/car_price_prediction.csv")

# Inspect the most expensive records
print("=== EXPENSIVE RECORDS ===")

expensive = df.nlargest(15, "Price")

print(
    expensive[
        [
            "Manufacturer",
            "Model",
            "Prod. year",
            "Category",
            "Engine volume",
            "Mileage",
            "Price",
        ]
    ].to_string(index=False)
)

# Inspect the cheapest records
print("\n=== CHEAPEST RECORDS ===")

cheap = df.nsmallest(15, "Price")

print(
    cheap[
        [
            "Manufacturer",
            "Model",
            "Prod. year",
            "Category",
            "Engine volume",
            "Mileage",
            "Price",
        ]
    ].to_string(index=False)
)
