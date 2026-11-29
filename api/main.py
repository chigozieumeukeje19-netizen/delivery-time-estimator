"""main.py  FastAPI backend.
Run from the project root:  uvicorn api.main:app --reload
Then open http://127.0.0.1:8000
"""
import sys
from pathlib import Path
from typing import Literal

import joblib
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from features import features_from_request, CATEGORICAL  # noqa: E402

bundle = joblib.load(ROOT / "models" / "model.pkl")
app = FastAPI(title="Delivery Time Estimator")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class Order(BaseModel):
    restaurant_lat: float = Field(..., ge=-90, le=90)
    restaurant_lon: float = Field(..., ge=-180, le=180)
    delivery_lat: float = Field(..., ge=-90, le=90)
    delivery_lon: float = Field(..., ge=-180, le=180)
    order_hour: int = Field(..., ge=0, le=23)
    weekday: int = Field(..., ge=0, le=6, description="0 = Monday, 6 = Sunday")
    rider_age: float = Field(..., ge=18, le=70)
    rider_rating: float = Field(..., ge=1, le=5)
    vehicle_condition: int = Field(..., ge=0, le=3)
    multiple_deliveries: int = Field(..., ge=0, le=3)
    weather: Literal["Sunny", "Cloudy", "Windy", "Fog", "Stormy", "Sandstorms"]
    traffic: Literal["Low", "Medium", "High", "Jam"]
    order_type: Literal["Snack", "Meal", "Drinks", "Buffet"]
    vehicle: Literal["motorcycle", "scooter", "electric_scooter", "bicycle"]
    festival: Literal["No", "Yes"]
    city_type: Literal["Metropolitian", "Urban", "Semi-Urban"]
    city_code: str = "Unknown"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/options")
def options():
    return {k: [v for v in vals if v != "Unknown"] for k, vals in CATEGORICAL.items()}


@app.post("/predict")
def predict(order: Order):
    X = features_from_request(order.model_dump())
    est = float(bundle["model"].predict(X)[0])
    lo = float(bundle["low"].predict(X)[0])
    hi = float(bundle["high"].predict(X)[0])
    lo, hi = min(lo, est), max(hi, est)          # keep the range around the estimate
    return {"estimated_minutes": round(est),
            "range_minutes": [round(lo), round(hi)],
            "distance_km": round(float(X["distance_km"].iloc[0]), 2)}


@app.get("/")
def home():
    return FileResponse(ROOT / "frontend" / "index.html")
