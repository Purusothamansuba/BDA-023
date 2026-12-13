# Unified Processed Data — BDA-023

- **Authoritative Unified Dataset**: `combined dataset/data/icrisat_imd_nasa_final_dataset.parquet` (29,235 rows × 147 columns, 1990–2015, 378 districts, 19 states).
- **Downstream Crop-Season Panel**: `main/data/crop_panel/icrisat_crop_season_final_v1.parquet` (long-format panel for 5 target crops, consumed by the FastAPI backend).
- **District-Crop Features**: `main/data/features/icrisat_district_crop_features_v1.parquet` (stability & climate sensitivity features for K-Means clustering).

## Contents
- [DATA_DICTIONARY.md](DATA_DICTIONARY.md)
- [INTEGRATION_METHODOLOGY.md](INTEGRATION_METHODOLOGY.md)
- [DATA_QUALITY_REPORT.md](DATA_QUALITY_REPORT.md)
- [USAGE_GUIDE.md](USAGE_GUIDE.md)
- [VISUALIZATION_GUIDE.md](VISUALIZATION_GUIDE.md)
