"""export_model.py
Converts the three LightGBM models in models/model.pkl into compact JSON so the
website can run them in the browser (no server needed). Also exports test cases
so web/model/predict.js can be checked against Python.
"""
import json, sys
from pathlib import Path
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from features import FEATURES, CATEGORICAL, NUMERIC  # noqa: E402
from split import load_split  # noqa: E402


def flatten(tree):
    """Each node: [feature, threshold, left, right] or leaf value as a number.
    Categorical thresholds are lists of category codes that go left."""
    nodes = []

    def walk(n):
        i = len(nodes)
        nodes.append(None)
        if "leaf_value" in n:
            nodes[i] = round(n["leaf_value"], 6)
            return i
        if n["decision_type"] == "==":
            thr = [int(x) for x in str(n["threshold"]).split("||")]
        else:
            thr = n["threshold"]
        left, right = walk(n["left_child"]), walk(n["right_child"])
        nodes[i] = [n["split_feature"], thr, left, right]
        return i

    walk(tree["tree_structure"])
    return nodes


def export(model):
    d = model.booster_.dump_model()
    return [flatten(t) for t in d["tree_info"]]


bundle = joblib.load(ROOT / "models" / "model.pkl")
out = {
    "features": FEATURES,
    "numeric": NUMERIC,
    "categories": CATEGORICAL,
    "estimate": export(bundle["model"]),
    "low": export(bundle["low"]),
    "high": export(bundle["high"]),
}
metrics = json.load(open(ROOT / "reports" / "metrics.json"))

(ROOT / "web" / "model" / "model.json").write_text(json.dumps(out, separators=(",", ":")))

# test cases for the JS check
_, _, Xte, _, _ = load_split()
sample = Xte.sample(500, random_state=0)
rows = []
for _, r in sample.iterrows():
    rows.append([float(r[f]) if f in NUMERIC else int(r[f].__index__() if False else CATEGORICAL[f].index(r[f]))
                 for f in FEATURES])
cases = {"rows": rows,
         "estimate": bundle["model"].predict(sample).tolist(),
         "low": bundle["low"].predict(sample).tolist(),
         "high": bundle["high"].predict(sample).tolist()}
(ROOT / "scripts" / "test_cases.json").write_text(json.dumps(cases))
print("model.json size:", round((ROOT / "web/model/model.json").stat().st_size / 1e6, 2), "MB")

# extra data the website needs: feature importance and city map centers
import pandas as pd  # noqa: E402
from features import build_features  # noqa: E402
imp = bundle["model"].booster_.feature_importance("gain")
imp = (imp / imp.sum() * 100).round(1)
df = pd.read_csv(ROOT / "data" / "clean_data.csv")
codes = build_features(df)["city_code"].astype(str)
centers = (df.assign(code=codes).groupby("code")[["Restaurant_latitude", "Restaurant_longitude"]]
           .median().round(4))
meta = {"importance": dict(zip(FEATURES, imp.tolist())),
        "cities": {c: [r.Restaurant_latitude, r.Restaurant_longitude] for c, r in centers.iterrows()},
        "metrics": metrics}
(ROOT / "web" / "model" / "meta.json").write_text(json.dumps(meta, indent=1))
print("meta.json written")
