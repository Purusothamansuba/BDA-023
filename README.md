# BDA-023: Yield Stability Segmentation

> **Domain:** Agricultural Data Analytics | **SDG Alignment:** SDG 2 (Zero Hunger) & SDG 13 (Climate Action)  
> **Authors:** Purushothaman P, Thiyanesh K

## Overview

**BDA-023: Yield Stability Segmentation** groups Indian agricultural districts by how **stable** their crop yields are and how **sensitive** they are to climate variability (rainfall, temperature, and solar radiation) from **1990 to 2015**.

The project integrates three primary data sources:
1. **ICRISAT District-Level Database** (crop area, production, yield, inputs)
2. **IMD (India Meteorological Department)** 0.25° × 0.25° gridded daily rainfall
3. **NASA POWER** Agroclimatology daily weather (`T2M`, `T2M_MAX`, `T2M_MIN`, `ALLSKY_SFC_SW_DWN`, `PRECTOTCORR`)

## Key Features

- **FastAPI Backend (`main/app/backend/main.py`)**: Serves overview KPIs, crop-wise K-Means clustering metrics & profiles, climate sensitivity data, district time-series, and GeoJSON boundaries.
- **React + Vite Dashboard (`main/app/frontend/`)**: Interactive India choropleth map (`Leaflet`), cluster & climate charts (`Recharts`), **Cross-Crop & District Comparison**, and a searchable/sortable **Data Explorer** with CSV export.
- **Jupyter Notebooks (`notebooks/`)**: 6 reproducible notebooks covering exploration, preprocessing, EDA, feature engineering, K-Means clustering, and baseline modeling.

## Quick Start

### 1. Backend (FastAPI)
```bash
pip install -r requirements.txt
uvicorn main:app --reload --app-dir main/app/backend --port 8000
```

### 2. Frontend (React + Vite)
```bash
cd main/app/frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Installation Guide](docs/INSTALLATION.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Data Dictionary](docs/DATA_DICTIONARY.md)
- [Methodology](docs/METHODOLOGY.md)
- [Testing Report](reports/TESTING_REPORT.md)
- [Notebooks Index](notebooks/README.md)
- [Contributing Guide](CONTRIBUTING.md)
