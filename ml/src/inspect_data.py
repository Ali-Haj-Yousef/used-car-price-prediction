
import pandas as pd

DATA_PATH = "data/raw/car_price_prediction.csv"

df = pd.read_csv(DATA_PATH)

print("Dataset shape:", df.shape)

print("\nColumn names:")
print(df.columns.tolist())

print("\nData types:")
print(df.dtypes)

print("\nMissing values:")
print(df.isnull().sum())

print("\nPrice statistics:")
print(df["Price"].describe())

print("\nDuplicate rows:", df.duplicated().sum())

print("\nUnique values in categorical columns:")
for col in df.select_dtypes(include="object").columns:
    print(f"{col}: {df[col].nunique()} unique values")

print("\nPrice distribution:")
print("Prices above 100,000:", (df["Price"] > 100000).sum())
print("Prices equal to or below 0:", (df["Price"] <= 0).sum())
