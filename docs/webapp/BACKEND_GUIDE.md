# Backend Guide — BDA-023

- **Entry**: `main/app/backend/main.py`
- **Startup**: `uvicorn main:app --reload --app-dir main/app/backend --port 8000`
- **Data Loading**: Loads `FEATURES_DF`, `PANEL_DF`, `METRICS_ALL`, `PROFILES_BY_CROP`, `LABELLED_BY_CROP`, and `DISTRICT_GEOJSON` once at startup.
- **Error Handling**: `_norm_crop()` raises `404` for unknown crops; `get_district_detail()` raises `404` if district is not found.
