"""Shared time-based split: the latest 20% of order dates are the test set,
so the model is always judged on days it has never seen."""
import pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
from features import build_features, TARGET


def load_split(path=ROOT / "data" / "clean_data.csv", test_frac=0.2):
    df = pd.read_csv(path)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    df = df.sort_values("Order_Date").reset_index(drop=True)
    dates = sorted(df["Order_Date"].unique())
    cutoff = dates[int(len(dates) * (1 - test_frac))]
    train, test = df[df["Order_Date"] < cutoff], df[df["Order_Date"] >= cutoff]
    return (build_features(train), train[TARGET].values,
            build_features(test), test[TARGET].values, cutoff)
