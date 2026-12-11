# BDA-023: Yield Stability Segmentation (`main`)

Self-contained snapshot of the frozen v1 datasets, clustering results, geography, and documentation.

- `config/`: Unified season and clustering configuration (`season_config.py`).
- `data/master/`: Master district-year table (`icrisat_imd_nasa_master_v1.parquet`, 11,372 rows).
- `data/crop_panel/`: Crop-season aligned panel (`icrisat_crop_season_final_v1.parquet`, 30,541 rows).
- `data/features/`: District-crop stability & sensitivity features (`icrisat_district_crop_features_v1.parquet`, 1,231 rows).
- `geography/`: NWIC boundaries, crosswalk, match status, and simplified map GeoJSON.
- `clustering/`: Final best-of-10 cluster profiles, labelled districts, k-selection metrics/plots, and reference scripts.
- `docs/`: Data dictionaries, build/limitation reports, and exploratory figures.
- `app/`: Reserved for the Streamlit application.
