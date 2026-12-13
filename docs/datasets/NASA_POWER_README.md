# NASA POWER Agroclimatology Dataset

- **Source**: NASA POWER `AG` community daily weather (`19900101`–`20151231`)
- **Variables**: `T2M`, `T2M_MAX`, `T2M_MIN`, `ALLSKY_SFC_SW_DWN`, `PRECTOTCORR`
- **Location**: `data/raw/NASA_POWER/`, `data/processed/NASA_POWER/`
- **Processing**: Downloaded via `scripts/NASA_POWER/NASA_POWER_download.py`, spatially mapped via `extract_district_daily_nasa.py`, and aggregated seasonally via `aggregate_seasonal_nasa.py`.
