# 03. NASA POWER Processing

- **Scripts**: `scripts/NASA_POWER/NASA_POWER_download.py`, `NASA_POWER_JSON_TO_CSV.py`, `extract_district_daily_nasa.py`, `aggregate_seasonal_nasa.py`
- **Input**: NASA POWER `AG` community daily API (`19900101`–`20151231`)
- **Logic**: Caches JSONs, converts to CSV, maps coordinates to district polygons, filters `-900` fill values to `NaN`, and aggregates seasonal temperature, solar radiation, and precipitation.
