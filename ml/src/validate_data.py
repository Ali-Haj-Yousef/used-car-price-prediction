import pandas as pd

df = pd.read_csv("data/processed/cleaned_cars.csv")

print("=== DATASET SHAPE ===")
print(df.shape)

print("\n=== DATA TYPES ===")
print(df.dtypes)

print("\n=== MISSING VALUES ===")
print(df.isnull().sum())

print("\n=== DUPLICATE ROWS ===")
print(df.duplicated().sum())

print("\n=== PRICE SUMMARY ===")
print(df["Price"].describe())

print("\n=== ENGINE VOLUME EXAMPLES ===")
print(df["Engine volume"].head(10).tolist())

print("\n=== MILEAGE EXAMPLES ===")
print(df["Mileage"].head(10).tolist())

print("\n=== TURBO COUNTS ===")
print(df["Turbo"].value_counts())
