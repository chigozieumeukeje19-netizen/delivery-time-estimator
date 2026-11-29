# Pronto: Delivery Time Estimator

Predicts how many minutes a food delivery will take, using machine learning
trained on the Kaggle Food Delivery Dataset (41,872 cleaned orders).

**Live site:** https://chigozieumeukeje19-netizen.github.io/delivery-time-estimator/ (Nigerian cities: Lagos, Abuja, Port Harcourt, Ibadan, Enugu, Kano)

The website (`web/`) runs the trained LightGBM model directly in the browser: the trees are
exported to JSON by `scripts/export_model.py` and evaluated by `web/model/predict.js`, which
matches the Python model to within 0.0001 minutes. No server is needed.

**Notebook:** `notebooks/Delivery_Time_Estimator.ipynb` runs the whole pipeline in Google Colab
with pandas (Runtime > Run all, then upload `data/clean_data.csv`).

## Results (tested on 9 days the model never saw)

| Model | MAE (minutes) | R² |
|---|---|---|
| Always guess the average | 7.67 | 0.00 |
| Linear regression | 4.75 | 0.61 |
| **LightGBM (tuned)** | **3.13** | **0.83** |

On average the final model is off by about 3 minutes. It also gives a likely range
(10th to 90th percentile), which contained the real delivery time 76% of the time on the test days.

Biggest drivers: rider rating, traffic, weather, stacked deliveries and distance
(see `reports/feature_importance.png`).

## Run it

```bash
pip install -r requirements.txt
uvicorn api.main:app --reload
```

Open http://127.0.0.1:8000, press **Load sample order**, then **Estimate**.

To rebuild everything from the data (features, charts, tuning, training), run
`./run_all.sh` (Mac/Linux) or `run_all.bat` (Windows). This takes about a minute.
If `models/model.pkl` fails to load on your machine, run `python src/train.py` to retrain it.

## How it works

1. **Data** `data/clean_data.py` cleans the raw Kaggle file into `data/clean_data.csv`.
2. **Features** `src/features.py` adds distance (haversine, from the four coordinates),
   day of week, weekend flag and city code, and encodes the categories. Only information
   known when the order is placed is used, so pickup/prep time is left out on purpose.
3. **Split** `src/split.py` uses a time-based split: the last 20% of order dates is the
   test set, so the model is always tested on future days.
4. **Tuning** `src/tune.py` runs 25 random LightGBM settings and keeps the best
   (`models/best_params.json`).
5. **Training** `src/train.py` trains the baselines, the final model and the low/high range
   models, then saves `models/model.pkl`, `reports/metrics.json` and the charts.
6. **EDA** `src/eda.py` saves exploration charts to `reports/eda/`.
7. **Backend** `api/main.py` is a FastAPI service with `POST /predict`, `GET /options`,
   `GET /health`. Interactive docs are at http://127.0.0.1:8000/docs.
8. **Frontend** `frontend/index.html` is a form that calls the API and shows the estimate and range.

## Example API call

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d '{
  "restaurant_lat": 12.914264, "restaurant_lon": 77.6784,
  "delivery_lat": 12.984264, "delivery_lon": 77.7484,
  "order_hour": 19, "weekday": 4, "order_type": "Meal", "multiple_deliveries": 1,
  "weather": "Stormy", "traffic": "Jam", "city_type": "Metropolitian", "festival": "No",
  "rider_age": 29, "rider_rating": 4.6, "vehicle": "motorcycle", "vehicle_condition": 1}'
```

Response: `{"estimated_minutes": 23, "range_minutes": [17, 28], "distance_km": 10.87}`

## Rebuild the website model

```bash
python src/train.py
python scripts/export_model.py   # writes web/model/model.json and meta.json
```

To preview the site locally: `cd web && python -m http.server 8000`, then open http://localhost:8000.

## Project structure

```
web/        the Pronto website (index.html, app.js, styles.css, model/)
notebooks/  Google Colab notebook
scripts/    export_model.py
data/       clean_data.csv, clean_data.py
src/        features.py, split.py, eda.py, tune.py, train.py
models/     model.pkl, best_params.json
reports/    metrics.json, model_comparison.png, feature_importance.png,
            actual_vs_predicted.png, error_by_traffic.csv, eda/
api/        main.py
frontend/   index.html
```

## Limitations

- The data covers about 8 weeks in 2022 from Indian cities, so it will not transfer
  directly to Lagos or anywhere else without retraining on local data.
- Distance is straight-line, not road distance.
- "Metropolitian" is spelled that way in the source dataset and is kept for consistency.
