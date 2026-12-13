# IMD Gridded Rainfall Dataset

- **Source**: India Meteorological Department (IMD) 0.25° × 0.25° daily gridded rainfall
- **Location**: `data/raw/IMD/` (NetCDF `.nc`), `data/processed/IMD/` (Parquet)
- **Processing**: Spatially joined to `icrisat_approved_boundaries.geojson` via `scripts/IMD/extract_district_daily_rainfall.py` and aggregated to Kharif (Jun–Sep), Rabi (Oct–Feb), and Summer (Mar–May) via `scripts/IMD/aggregate_seasonal_rainfall.py`.
