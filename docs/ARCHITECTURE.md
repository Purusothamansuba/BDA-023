# System Architecture — BDA-023

## 1. High-Level Architecture

1. **Data Layer (`main/data/`, `combined dataset/`)**:
   - `icrisat_crop_season_final_v1.parquet`: Crop-season panel (1990–2015) for 5 target crops.
   - `icrisat_district_crop_features_v1.parquet`: District-crop level stability & climate sensitivity features.
   - `main/clustering/results/`: K-Means cluster profiles (`final_*_profiles.csv`) and labelled districts (`final_*_labelled_districts.csv`).
   - `main/geography/district_boundaries_map.geojson`: NWIC district polygons enriched with cluster assignments.

2. **Backend (`main/app/backend/main.py`)**:
   - Built with **FastAPI**. Loads parquet, CSV, and GeoJSON artifacts into memory at startup.
   - Exposes REST endpoints under `/api/*` with CORS enabled.

3. **Frontend (`main/app/frontend/`)**:
   - Built with **React 18**, **Vite 6**, **Tailwind CSS 4**, **Recharts**, and **React-Leaflet**.
   - Proxies `/api` requests to `http://127.0.0.1:8000` during development (`vite.config.js`).
