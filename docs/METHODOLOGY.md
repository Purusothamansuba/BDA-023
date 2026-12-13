# Methodology — BDA-023

1. **Data Collection & Integration**:
   - ICRISAT district-level crop statistics (1990–2015) are cleaned (`-1` sentinels converted to `NULL`).
   - District names are mapped to NWIC polygons via `icrisat_nwic_crosswalk.csv`.
   - IMD 0.25° × 0.25° gridded rainfall and NASA POWER daily weather are spatially aggregated to districts and Indian agricultural seasons (`Kharif`: Jun–Sep, `Rabi`: Oct–Mar, `Annual`: Jan–Dec).
2. **Feature Engineering**:
   - District-crop stability metrics (`mean_yield`, `detrended_yield_cv`, trend slope) and climate sensitivity metrics (`rain_mean`, `rain_cv`, `rain_yield_corr`, `drought_year_yield_drop`) are computed.
3. **K-Means Clustering**:
   - Features are standardized (`StandardScaler`) and clustered per crop using Spark MLlib `KMeans` for `k = 2..10`, evaluated via WSSSE (Elbow) and Silhouette Score.
