"""eda.py  Quick exploratory charts for the presentation, saved in reports/eda/"""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from split import ROOT
from features import build_features, TARGET

df = pd.read_csv(ROOT / "data" / "clean_data.csv")
X = build_features(df); X["minutes"] = df[TARGET]
out = ROOT / "reports" / "eda"; out.mkdir(parents=True, exist_ok=True)
BLUE = "#2f6fde"

def save(name, title, xlabel, ylabel):
    plt.title(title); plt.xlabel(xlabel); plt.ylabel(ylabel)
    plt.tight_layout(); plt.savefig(out / name, dpi=150); plt.close()

plt.figure(figsize=(7, 4)); plt.hist(X["minutes"], bins=45, color=BLUE)
save("1_delivery_time_distribution.png", "How long deliveries take", "Minutes", "Orders")

plt.figure(figsize=(7, 4))
X.groupby(pd.cut(X["distance_km"], range(0, 23, 2)), observed=True)["minutes"].mean().plot(marker="o", color=BLUE)
save("2_time_vs_distance.png", "Longer distance, longer delivery", "Distance (km)", "Avg minutes")

plt.figure(figsize=(7, 4))
X.groupby("traffic", observed=True)["minutes"].mean().reindex(["Low", "Medium", "High", "Jam"]).plot.bar(color=BLUE)
save("3_time_by_traffic.png", "Traffic effect", "Traffic", "Avg minutes")

plt.figure(figsize=(7, 4))
X.groupby("weather", observed=True)["minutes"].mean().sort_values().plot.bar(color=BLUE)
save("4_time_by_weather.png", "Weather effect", "Weather", "Avg minutes")

plt.figure(figsize=(7, 4))
X.groupby("order_hour")["minutes"].mean().plot(marker="o", color=BLUE)
save("5_time_by_hour.png", "Rush hours", "Hour ordered", "Avg minutes")

plt.figure(figsize=(7, 4))
X.groupby("multiple_deliveries")["minutes"].mean().plot.bar(color=BLUE)
save("6_time_by_multiple_deliveries.png", "Stacked orders slow things down", "Other deliveries on the same trip", "Avg minutes")

plt.figure(figsize=(7, 4))
X.groupby(pd.cut(X["rider_rating"], [0, 3.5, 4, 4.5, 4.8, 5]), observed=True)["minutes"].mean().plot.bar(color=BLUE)
save("7_time_by_rider_rating.png", "Higher rated riders are faster", "Rider rating", "Avg minutes")
print("Saved charts to", out)
