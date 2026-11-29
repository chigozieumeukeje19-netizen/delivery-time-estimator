"""clean_data.py
Cleans the Kaggle "Food Delivery Dataset" (gauravmalik26) train.csv.

Usage:
    python clean_data.py train.csv clean_data.csv
"""
import sys
import numpy as np
import pandas as pd

RAW = sys.argv[1] if len(sys.argv) > 1 else "train.csv"
OUT = sys.argv[2] if len(sys.argv) > 2 else "clean_data.csv"

df = pd.read_csv(RAW)
print(f"Raw shape: {df.shape}")

# 1. Tidy column names and text -------------------------------------------
df.columns = df.columns.str.strip()
for col in df.select_dtypes(include="object").columns:
    df[col] = df[col].str.strip()
# the dataset stores missing values as the text "NaN"
df = df.replace({"NaN": np.nan, "nan": np.nan, "": np.nan})

# 2. Remove duplicates ------------------------------------------------------
before = len(df)
df = df.drop_duplicates()
if "ID" in df.columns:
    df = df.drop_duplicates(subset="ID")
print(f"Duplicates removed: {before - len(df)}")

# 3. Fix wrong types / text prefixes ---------------------------------------
# target looks like "(min) 24"
df["Time_taken(min)"] = pd.to_numeric(
    df["Time_taken(min)"].astype(str).str.replace("(min)", "", regex=False).str.strip(),
    errors="coerce",
)
# weather looks like "conditions Sunny"
df["Weatherconditions"] = (
    df["Weatherconditions"].str.replace("conditions", "", regex=False).str.strip()
)

for col in ["Delivery_person_Age", "Delivery_person_Ratings", "multiple_deliveries",
            "Vehicle_condition"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df["Order_Date"] = pd.to_datetime(df["Order_Date"], format="%d-%m-%Y", errors="coerce")

# times -> hours/minutes
def to_minutes(s):
    t = pd.to_datetime(s, format="%H:%M:%S", errors="coerce")
    return t.dt.hour * 60 + t.dt.minute

df["ordered_min"] = to_minutes(df["Time_Orderd"])
df["picked_min"] = to_minutes(df["Time_Order_picked"])
df["order_hour"] = (df["ordered_min"] // 60)
# prep time, handling orders that cross midnight
df["prep_time_min"] = (df["picked_min"] - df["ordered_min"]) % (24 * 60)

# 4. Coordinates: some are negative or 0 -----------------------------------
coord_cols = ["Restaurant_latitude", "Restaurant_longitude",
              "Delivery_location_latitude", "Delivery_location_longitude"]
df[coord_cols] = df[coord_cols].abs()
df = df[(df["Restaurant_latitude"] > 0) & (df["Restaurant_longitude"] > 0)]

# 5. Missing values --------------------------------------------------------
df = df.dropna(subset=["Time_taken(min)"])  # no target, no use

for col in ["Delivery_person_Age", "Delivery_person_Ratings", "multiple_deliveries",
            "order_hour", "prep_time_min"]:
    df[col] = df[col].fillna(df[col].median())

for col in ["Weatherconditions", "Road_traffic_density", "Festival", "City",
            "Type_of_order", "Type_of_vehicle"]:
    df[col] = df[col].fillna("Unknown")

# 6. Outliers / impossible values ------------------------------------------
df = df[df["Delivery_person_Age"].between(18, 70)]
df = df[df["Delivery_person_Ratings"].between(1, 5)]
df = df[df["Time_taken(min)"].between(1, 120)]

# 7. Save -------------------------------------------------------------------
df = df.drop(columns=["ordered_min", "picked_min"])
df.to_csv(OUT, index=False)
print(f"Clean shape: {df.shape}")
print(f"Saved to {OUT}")
print("Remaining missing values:\n", df.isna().sum()[df.isna().sum() > 0])
