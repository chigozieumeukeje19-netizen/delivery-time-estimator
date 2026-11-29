@echo off
REM Rebuilds everything from clean_data.csv, then starts the app (Windows).
python src\features.py || exit /b
python src\eda.py || exit /b
python src\tune.py || exit /b
python src\train.py || exit /b
uvicorn api.main:app --reload
