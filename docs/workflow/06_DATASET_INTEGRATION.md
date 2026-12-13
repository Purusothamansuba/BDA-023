# 06. Dataset Integration

- **Scripts**: `scripts/ICRISAT/join_imd_icrisat.py`, `scripts/NASA_POWER/aggregate_seasonal_nasa.py`
- **Outputs**: `combined dataset/data/icrisat_imd_nasa_final_dataset.parquet`, `main/data/crop_panel/icrisat_crop_season_final_v1.parquet`
- **Logic**: Normalizes state/district keys and joins seasonal IMD rainfall and NASA POWER weather onto the ICRISAT panel.
