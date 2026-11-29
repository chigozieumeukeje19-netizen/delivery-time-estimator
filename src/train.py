"""train.py
1. Baselines: average time, and linear regression
2. Main model: LightGBM with the tuned settings from tune.py
3. Range models: 10th and 90th percentile, for a "25 to 32 min" style range
Saves models/model.pkl, reports/metrics.json and charts in reports/
"""
import json, warnings
import joblib
import numpy as np
import pandas as pd
import lightgbm as lgb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from split import load_split, ROOT
from features import FEATURES, CATEGORICAL

warnings.filterwarnings("ignore", category=Warning, module="lightgbm")
Xtr, ytr, Xte, yte, cutoff = load_split()
print(f"Train rows {len(Xtr)}, test rows {len(Xte)}, test starts {cutoff.date()}")


def score(name, pred):
    return {"model": name,
            "MAE": round(mean_absolute_error(yte, pred), 3),
            "RMSE": round(float(np.sqrt(mean_squared_error(yte, pred))), 3),
            "R2": round(r2_score(yte, pred), 3)}


results = []
# Baseline 1: always guess the average
results.append(score("Average time (baseline)", np.full(len(yte), ytr.mean())))

# Baseline 2: linear regression on one-hot features
oh_tr = pd.get_dummies(Xtr, columns=list(CATEGORICAL))
oh_te = pd.get_dummies(Xte, columns=list(CATEGORICAL)).reindex(columns=oh_tr.columns, fill_value=0)
lin = LinearRegression().fit(oh_tr, ytr)
results.append(score("Linear regression (baseline)", lin.predict(oh_te)))

# Main model
best = json.load(open(ROOT / "models" / "best_params.json"))["params"]
model = lgb.LGBMRegressor(subsample_freq=1, random_state=42, verbose=-1, **best)
model.fit(Xtr, ytr)
pred = model.predict(Xte)
results.append(score("LightGBM (tuned)", pred))

# Range models
q_params = {**best, "objective": "quantile"}
low = lgb.LGBMRegressor(alpha=0.1, subsample_freq=1, random_state=42, verbose=-1, **q_params).fit(Xtr, ytr)
high = lgb.LGBMRegressor(alpha=0.9, subsample_freq=1, random_state=42, verbose=-1, **q_params).fit(Xtr, ytr)
lo, hi = low.predict(Xte), high.predict(Xte)
coverage = float(np.mean((yte >= lo) & (yte <= hi)))

for r in results:
    print(f"{r['model']:32s} MAE {r['MAE']:6.2f}  RMSE {r['RMSE']:6.2f}  R2 {r['R2']:.3f}")
print(f"Range (10th to 90th pct) contains the real time {coverage:.0%} of the time")

# Save model bundle
joblib.dump({"model": model, "low": low, "high": high, "features": FEATURES},
            ROOT / "models" / "model.pkl")
json.dump({"test_start": str(cutoff.date()), "train_rows": len(Xtr), "test_rows": len(Xte),
           "results": results, "range_coverage": round(coverage, 3), "params": best},
          open(ROOT / "reports" / "metrics.json", "w"), indent=2)

# Charts
rep = ROOT / "reports"
imp = pd.Series(model.booster_.feature_importance("gain"), index=FEATURES).sort_values()
imp = imp / imp.sum() * 100
plt.figure(figsize=(8, 6)); imp.plot.barh(color="#2f6fde")
plt.xlabel("Share of importance (%)"); plt.title("What drives delivery time")
plt.tight_layout(); plt.savefig(rep / "feature_importance.png", dpi=150); plt.close()

plt.figure(figsize=(6, 6))
plt.scatter(yte, pred, s=4, alpha=0.25, color="#2f6fde")
plt.plot([10, 55], [10, 55], "k--", lw=1)
plt.xlabel("Actual minutes"); plt.ylabel("Predicted minutes")
plt.title(f"Actual vs predicted (test MAE {results[-1]['MAE']} min)")
plt.tight_layout(); plt.savefig(rep / "actual_vs_predicted.png", dpi=150); plt.close()

names = [r["model"].replace(" (", "\n(") for r in results]
plt.figure(figsize=(7, 4.5))
bars = plt.bar(names, [r["MAE"] for r in results], color=["#bbb", "#bbb", "#2f6fde"])
plt.bar_label(bars, fmt="%.2f"); plt.ylabel("MAE (minutes, lower is better)")
plt.title("Model comparison on unseen days")
plt.tight_layout(); plt.savefig(rep / "model_comparison.png", dpi=150); plt.close()

err = pd.DataFrame({"traffic": Xte["traffic"].astype(str), "abs_err": np.abs(yte - pred)})
err.groupby("traffic")["abs_err"].mean().round(2).to_csv(rep / "error_by_traffic.csv")
print("Saved models/model.pkl and reports/")
