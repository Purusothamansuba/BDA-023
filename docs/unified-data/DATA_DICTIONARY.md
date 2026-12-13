# Unified Data Dictionary — BDA-023

See `main/docs/dictionaries/` for full CSV dictionaries (`master_v1_data_dictionary.csv`, `v1_data_dictionary.csv`, `v1_features_data_dictionary.csv`).

Key columns in `icrisat_imd_nasa_final_dataset.parquet`:
- **Identifiers**: `State Code`, `Dist Code`, `State Name`, `Dist Name`, `Year`, `season_key`
- **Crop Yields (`Kg per ha`)**: `RICE YIELD (Kg per ha)`, `PEARL MILLET YIELD (Kg per ha)`, `CHICKPEA YIELD (Kg per ha)`, `GROUNDNUT YIELD (Kg per ha)`, `SUGARCANE YIELD (Kg per ha)`
- **IMD Rainfall (`mm`)**: `imd_total_rainfall_mm_kharif`, `imd_total_rainfall_mm_rabi`, `imd_total_rainfall_mm_summer`
- **NASA POWER**: `nasa_precip_total_mm`, `nasa_t2m_mean`, `nasa_t2m_max_abs`, `nasa_solar_mean`
