"""tune.py
Random search over LightGBM settings. Validation = the latest 20% of the
TRAINING dates, so the test set stays untouched until train.py.
Writes models/best_params.json
"""
import json, random, warnings
warnings.filterwarnings("ignore", category=Warning, module="lightgbm")
import numpy as np
import lightgbm as lgb
from sklearn.metrics import mean_absolute_error
from split import load_split, ROOT

X, y, _, _, _ = load_split()
cut = int(len(X) * 0.8)                      # data is sorted by date
Xtr, ytr, Xva, yva = X.iloc[:cut], y[:cut], X.iloc[cut:], y[cut:]

space = {
    "num_leaves": [15, 31, 63, 127],
    "learning_rate": [0.02, 0.03, 0.05, 0.08],
    "min_child_samples": [10, 20, 40, 80],
    "subsample": [0.7, 0.8, 0.9, 1.0],
    "colsample_bytree": [0.6, 0.8, 1.0],
    "reg_lambda": [0.0, 1.0, 5.0],
}
random.seed(42)
best, results = None, []
for i in range(25):
    p = {k: random.choice(v) for k, v in space.items()}
    m = lgb.LGBMRegressor(n_estimators=3000, subsample_freq=1, random_state=42,
                          verbose=-1, **p)
    m.fit(Xtr, ytr, eval_set=[(Xva, yva)], eval_metric="l1",
          callbacks=[lgb.early_stopping(100, verbose=False)])
    mae = mean_absolute_error(yva, m.predict(Xva))
    p["n_estimators"] = int(m.best_iteration_)
    results.append({"mae": round(mae, 4), **p})
    if best is None or mae < best[0]:
        best = (mae, p)
    print(f"trial {i+1:2d}  val MAE {mae:.3f}  {p}")

print(f"\nBest validation MAE: {best[0]:.3f}")
json.dump({"val_mae": round(best[0], 4), "params": best[1], "all_trials": results},
          open(ROOT / "models" / "best_params.json", "w"), indent=2)
print("Saved models/best_params.json")
