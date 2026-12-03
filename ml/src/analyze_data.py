
import pandas as pd

df = pd.read_csv("data/raw/car_price_prediction.csv")

# 1. Investigate duplicates
print("=== DUPLICATES ===")
print("Exact duplicate rows:", df.duplicated().sum())
print(
    "Duplicates excluding ID:",
    df.drop(columns=["ID"]).duplicated().sum()
)

print("\nExample duplicate records:")
duplicates = df[
    df.drop(columns=["ID"]).duplicated(keep=False)
]
print(duplicates.head(10))

# 2. Investigate extreme prices
print("\n=== PRICE DISTRIBUTION ===")
print(df["Price"].quantile([0, 0.25, 0.5, 0.75, 0.90, 0.95, 0.99, 1]))

print("\nMost expensive cars:")
print(
    df.nlargest(10, "Price")[
        ["ID", "Manufacturer", "Model", "Prod. year", "Price"]
    ]
)

print("\nCheapest cars:")
print(
    df.nsmallest(10, "Price")[
        ["ID", "Manufacturer", "Model", "Prod. year", "Price"]
    ]
)

# 3. Inspect text-formatted numerical columns
print("\n=== LEVY EXAMPLES ===")
print(df["Levy"].value_counts().head(15))

print("\n=== ENGINE VOLUME EXAMPLES ===")
print(df["Engine volume"].value_counts().head(15))

print("\n=== MILEAGE EXAMPLES ===")
print(df["Mileage"].head(15).tolist())

# 4. Inspect doors
print("\n=== DOORS ===")
print(df["Doors"].value_counts())

# 5. Inspect ID uniqueness
print("\n=== ID ===")
print("Unique IDs:", df["ID"].nunique())
print("Total rows:", len(df))
