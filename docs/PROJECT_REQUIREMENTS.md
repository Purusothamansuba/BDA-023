# Project Requirements — BDA-023: Yield Stability Segmentation

## 1. Project Overview
BDA-023 segments Indian agricultural districts by crop yield stability and climate sensitivity (1990–2015) using ICRISAT district-level crop data, IMD 0.25° × 0.25° gridded rainfall, and NASA POWER agroclimatology data.

## 2. Problem Statement & Objectives
- Integrate multi-source agricultural and climate datasets at the district-season level.
- Quantify yield stability (mean yield, detrended CV, trend slope) and climate sensitivity (rainfall-yield correlation, drought-year yield drop).
- Cluster districts per crop using Spark MLlib K-Means (`k = 2..10`) evaluated via WSSSE and Silhouette Score.
- Expose results via a FastAPI backend and React + Vite interactive dashboard.

## 3. Functional Requirements
- **Backend (`main/app/backend/main.py`)**: Serve `/api/health`, `/api/overview`, `/api/crops/{crop}`, `/api/climate/{crop}`, `/api/districts`, `/api/districts/{crop}/{state_code}/{dist_code}`, and `/api/geography/{crop}`.
- **Frontend (`main/app/frontend/`)**: Interactive India choropleth map, cluster/climate charts, cross-crop & district comparison, searchable/sortable Data Explorer with CSV export.
- **Notebooks (`notebooks/`)**: Reproducible exploration, preprocessing, EDA, feature engineering, clustering, and baseline modeling.

## 4. Non-Functional & Environment Requirements
- **Python**: 3.10+ (`fastapi`, `uvicorn`, `pandas`, `pyarrow`, `numpy`, `scikit-learn`, `matplotlib`, `jupyter`).
- **Node.js**: 18+ (`react`, `vite`, `tailwindcss`, `recharts`, `react-leaflet`, `lucide-react`).
- **Data**: Pre-built parquet, CSV, and GeoJSON artifacts in `main/data/`, `main/clustering/`, and `main/geography/`.
