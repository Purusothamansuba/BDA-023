# Data Quality Report — BDA-023

- **Dimensions**: 29,235 rows × 147 columns (`icrisat_imd_nasa_final_dataset.parquet`).
- **0.0% Missingness**: Core identifiers (`State Code`, `Dist Code`, `State Name`, `Dist Name`, `Year`, `season_key`), all 9 IMD seasonal rainfall columns, and core NASA POWER seasonal aggregates.
- **Low Missingness (< 6%)**: Crop yields (0.25%–3.94%), fertilizer consumption (~1.44%), derived NASA ratios.
- **Higher Missingness**: `GROSS IRRIGATED AREA (1000 ha)` (14.68%), `TOTAL AGRICULTURAL LABOUR POPULATION (1000 Number)` (88.61%).
