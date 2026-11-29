#!/usr/bin/env bash
# Rebuilds everything from clean_data.csv, then starts the app.
set -e
python src/features.py
python src/eda.py
python src/tune.py
python src/train.py
uvicorn api.main:app --reload
