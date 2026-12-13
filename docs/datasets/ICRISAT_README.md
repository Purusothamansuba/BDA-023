# ICRISAT District-Level Dataset

- **Source**: ICRISAT District-Level Database (DLD)
- **Location**: `data/raw/ICRISAT/` (raw), `data/processed/ICRISAT/` (cleaned)
- **Coverage**: 1990–2015, 378 unique districts across 19 states
- **Target Crops**: `RICE`, `PEARL MILLET`, `GROUNDNUT`, `CHICKPEA`, `SUGARCANE`
- **Cleaning**: `-1` sentinel values converted to `NULL` via `scripts/ICRISAT/ICRISAT_spark_cleaning.py`.
