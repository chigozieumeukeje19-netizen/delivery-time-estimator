"""features.py
Turns clean_data.csv rows (or a single API request) into model inputs.
Only uses information known at the moment the order is placed,
so prep_time_min is deliberately left out.
"""
import numpy as np
import pandas as pd

CATEGORICAL = {
    "weather": ["Sunny", "Cloudy", "Windy", "Fog", "Stormy", "Sandstorms", "Unknown"],
    "traffic": ["Low", "Medium", "High", "Jam", "Unknown"],
    "order_type": ["Snack", "Meal", "Drinks", "Buffet", "Unknown"],
    "vehicle": ["motorcycle", "scooter", "electric_scooter", "bicycle", "Unknown"],
    "festival": ["No", "Yes", "Unknown"],
    "city_type": ["Metropolitian", "Urban", "Semi-Urban", "Unknown"],
    "city_code": ["JAP", "BANG", "SUR", "HYD", "MUM", "COIMB", "INDO", "CHEN", "PUNE",
                  "MYS", "RANCHI", "VAD", "KOC", "KOL", "LUDH", "KNP", "GOA", "ALH",
                  "AURG", "AGR", "DEH", "BHP", "Unknown"],
}

NUMERIC = ["distance_km", "order_hour", "weekday", "is_weekend", "rider_age",
           "rider_rating", "vehicle_condition", "multiple_deliveries"]

FEATURES = NUMERIC + list(CATEGORICAL)
TARGET = "Time_taken(min)"


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Works on the clean CSV columns."""
    out = pd.DataFrame(index=df.index)
    out["distance_km"] = haversine_km(df["Restaurant_latitude"], df["Restaurant_longitude"],
                                      df["Delivery_location_latitude"],
                                      df["Delivery_location_longitude"])
    date = pd.to_datetime(df["Order_Date"])
    out["order_hour"] = df["order_hour"].astype(float)
    out["weekday"] = date.dt.weekday
    out["is_weekend"] = (out["weekday"] >= 5).astype(int)
    out["rider_age"] = df["Delivery_person_Age"].astype(float)
    out["rider_rating"] = df["Delivery_person_Ratings"].astype(float)
    out["vehicle_condition"] = df["Vehicle_condition"].astype(float)
    out["multiple_deliveries"] = df["multiple_deliveries"].astype(float)

    out["weather"] = df["Weatherconditions"]
    out["traffic"] = df["Road_traffic_density"]
    out["order_type"] = df["Type_of_order"]
    out["vehicle"] = df["Type_of_vehicle"]
    out["festival"] = df["Festival"]
    out["city_type"] = df["City"]
    out["city_code"] = df["Delivery_person_ID"].astype(str).str.split("RES").str[0]
    return set_categories(out)


def set_categories(out: pd.DataFrame) -> pd.DataFrame:
    """Fixed category lists so training and the API encode identically."""
    for col, cats in CATEGORICAL.items():
        vals = out[col].where(out[col].isin(cats), "Unknown")
        out[col] = pd.Categorical(vals, categories=cats)
    return out[FEATURES]


def features_from_request(r: dict) -> pd.DataFrame:
    """One order from the API/frontend -> one feature row."""
    row = {
        "distance_km": haversine_km(r["restaurant_lat"], r["restaurant_lon"],
                                    r["delivery_lat"], r["delivery_lon"]),
        "order_hour": float(r["order_hour"]),
        "weekday": int(r["weekday"]),
        "is_weekend": int(int(r["weekday"]) >= 5),
        "rider_age": float(r["rider_age"]),
        "rider_rating": float(r["rider_rating"]),
        "vehicle_condition": float(r["vehicle_condition"]),
        "multiple_deliveries": float(r["multiple_deliveries"]),
        "weather": r["weather"], "traffic": r["traffic"],
        "order_type": r["order_type"], "vehicle": r["vehicle"],
        "festival": r["festival"], "city_type": r["city_type"],
        "city_code": r.get("city_code", "Unknown"),
    }
    return set_categories(pd.DataFrame([row]))


if __name__ == "__main__":
    import sys
    src = sys.argv[1] if len(sys.argv) > 1 else "data/clean_data.csv"
    dst = sys.argv[2] if len(sys.argv) > 2 else "data/features.csv"
    df = pd.read_csv(src)
    X = build_features(df)
    X[TARGET] = df[TARGET]
    X["Order_Date"] = df["Order_Date"]
    X.to_csv(dst, index=False)
    print(f"Saved {X.shape} to {dst}")
