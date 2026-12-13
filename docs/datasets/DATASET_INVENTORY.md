# Dataset Inventory — BDA-023

| Dataset | Location | Format | Role |
| :--- | :--- | :--- | :--- |
| ICRISAT Raw | `data/raw/ICRISAT/` | CSV / XLS | Source district-level crop area, production, yield (1990–2015) |
| IMD Gridded Rainfall | `data/raw/IMD/` | NetCDF (`.nc`) | Source 0.25° × 0.25° daily rainfall |
| NASA POWER Weather | `data/raw/NASA_POWER/` | JSON / CSV | Source daily `T2M`, `T2M_MAX`, `T2M_MIN`, `ALLSKY_SFC_SW_DWN`, `PRECTOTCORR` |
| District Boundaries | `boundary_coordinates/` | GeoJSON / Shapefile | NWIC district boundary polygons |
| Combined Dataset | `combined dataset/data/icrisat_imd_nasa_final_dataset.parquet` | Parquet | Unified 29,235 × 147 district-year-season dataset |
| Crop-Season Panel | `main/data/crop_panel/icrisat_crop_season_final_v1.parquet` | Parquet | Long-format panel for 5 target crops |
| District-Crop Features | `main/data/features/icrisat_district_crop_features_v1.parquet` | Parquet | Stability & climate sensitivity features for clustering |
| Clustering Results | `main/clustering/results/` | CSV | Per-crop cluster profiles & labelled districts |
