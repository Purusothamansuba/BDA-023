# 02. IMD Processing

- **Scripts**: `scripts/IMD/extract_district_daily_rainfall.py`, `scripts/IMD/aggregate_seasonal_rainfall.py`
- **Input**: `data/raw/IMD/` (`.nc` NetCDF files) + `icrisat_approved_boundaries.geojson`
- **Logic**: Spatially joins 0.25° × 0.25° grid points to district polygons (with `cKDTree` nearest-neighbor fallback), then aggregates daily rainfall into Kharif (Jun–Sep), Rabi (Oct–Feb), and Summer (Mar–May) totals, rainy days (`>= 2.5 mm`), and maxima.
