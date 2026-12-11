# BDA-023: Yield Stability Segmentation — Project Documentation

> **Domain**: Agricultural Data Analytics | **SDG Alignment**: SDG 2 (Zero Hunger) & SDG 13 (Climate Action)  
> **Authors**: Purushothaman P, Thiyanesh K  
> **Project Guide**: `BDA-023_Project_Guide.pdf`

---

## 1. Project Overview

**BDA-023: Yield Stability Segmentation** aims to group Indian agricultural districts by how **stable** their crop yields are and how **sensitive** they are to climate variability (rainfall, temperature, and solar radiation).

Using **Apache Spark** for large-scale data cleaning and feature engineering alongside **Python / GeoPandas / xarray** for spatial climate extraction, the pipeline integrates three primary data sources:
1. **ICRISAT District-Level Database** (crop area, production, yield, inputs, and weather)
2. **IMD (India Meteorological Department)** 0.25° × 0.25° gridded daily rainfall (`.nc` NetCDF)
3. **NASA POWER** Agroclimatology (`AG`) daily weather (`T2M`, `T2M_MAX`, `T2M_MIN`, `ALLSKY_SFC_SW_DWN`, `PRECTOTCORR`)

The resulting combined dataset (`combined dataset/data/icrisat_imd_nasa_final_dataset.parquet`) provides a clean, district-year-season aligned foundation for downstream **K-Means clustering** in Spark MLlib, cluster profiling, and rule-based agricultural recommendations.

---

## 2. Repository Structure

```text
BDA-023/
├── config/
│   └── season_config.py                 # Year bounds, minimum coverage thresholds, crop-season & climate source definitions
├── boundary_coordinates/
│   ├── district_nwic.GeoJSON            # NWIC district boundary polygons
│   └── district_nwic_shp/               # Shapefile equivalents (.shp, .dbf, .prj, .shx)
├── data/
│   ├── raw/                             # Raw ICRISAT CSV/XLS, IMD NetCDF, NASA POWER JSON/CSV
│   └── processed/
│       ├── ICRISAT/                     # Cleaned parquet, district features, climate-joined & model feature parquets
│       ├── IMD/                         # District daily & seasonal rainfall parquets + coverage audit
│       ├── NASA_POWER/                  # District daily & seasonal NASA weather parquets
│       └── district_mapping/            # ICRISAT-to-NWIC crosswalks, approved GeoJSON boundaries, audit CSVs
├── combined dataset/
│   ├── data/
│   │   └── icrisat_imd_nasa_final_dataset.parquet
│   ├── text/
│   │   ├── dataset_summary.txt          # Summary statistics & top crop-feature correlations
│   │   └── column_missingness.csv       # Missingness % for all 147 columns
│   └── visualization/                   # Boxplots, mean crop yields, records by year
├── scripts/
│   ├── ICRISAT/                         # Spark cleaning, feature engineering, crosswalks, climate joins, model features
│   ├── IMD/                             # NetCDF spatial extraction & seasonal aggregation
│   └── NASA_POWER/                      # API download, JSON-to-CSV, spatial extraction & seasonal aggregation
└── visualization/
    └── ICRISAT_dataset_visualization/   # Exploratory plots (distributions, trends, correlations, coverage)
```

---

## 3. Configuration (`config/season_config.py`)

- **Temporal Scope**: `START_YEAR = 1990`, `END_YEAR = 2015`
- **Coverage Thresholds**: `MIN_DISTRICT_YEARS = 20`, `MIN_CROP_YEARS = 18`
- **Target Crops & Seasons**:
  - **Kharif** (Jun–Sep): `RICE`, `PEARL MILLET`, `GROUNDNUT`
  - **Rabi** (Oct–Mar, crosses year): `CHICKPEA`
  - **Annual** (Jan–Dec): `SUGARCANE`
- **Climate Roles**:
  - `IMD`: Primary rainfall (`RAINFALL`, mm)
  - `NASA_POWER`: Temperature & solar (`T2M`, `T2M_MAX`, `T2M_MIN`, `ALLSKY_SFC_SW_DWN`)
  - `NASA_RAINFALL`: Rainfall cross-validation (`PRECTOTCORR`)

---

## 4. Data Pipeline & Scripts

### 4.1 ICRISAT Cleaning & District Crosswalk (`scripts/ICRISAT/`)
| Script | Purpose |
| :--- | :--- |
| `ICRISAT_spark_cleaning.py` | PySpark job (`local[*]`, 4g driver). Loads `data/raw/ICRISAT.csv`, strips column names, converts `-1` sentinel values in numeric columns to `NULL`, and filters/outputs `icrisat_cleaned`, `district_lookup`, and `district_coverage`. |
| `ICRISAT_feature_engineering.py` | PySpark job that melts the 5 crop yield columns into long format (`Crop`, `Yield`) and computes district-level stability/climate features. |
| `ICRISAT_dataset_analysis.py` & `ICRISAT_dataset_visualization.py` | Exploratory analysis and visualization of raw/cleaned ICRISAT data (saved under `visualization/ICRISAT_dataset_visualization/`). |
| `district_crosswalk.py`, `build_seed_crosswalk.py`, `district_match_suggestions.py`, `triage_pending_crosswalk.py`, `resolve_crosswalk_geometries.py`, `finalize_crosswalk.py` | Resolves historical ICRISAT district names/boundaries to NWIC polygons (`icrisat_nwic_crosswalk.csv` and `icrisat_approved_boundaries.geojson`), handling splits, renames, and fuzzy matching. |

### 4.2 IMD Gridded Rainfall (`scripts/IMD/`)
| Script | Purpose |
| :--- | :--- |
| `extract_district_daily_rainfall.py` | Reads `RF25_ind*_rfp25.nc` NetCDF files via `xarray`, spatially joins grid points to `icrisat_approved_boundaries.geojson` (with `cKDTree` nearest-neighbor fallback for small polygons), and outputs `district_daily_rainfall.parquet`. |
| `aggregate_seasonal_rainfall.py` | Maps daily rainfall to Indian agricultural seasons (`kharif`: Jun–Sep, `rabi`: Oct–Feb, `summer`: Mar–May), computes rainy days (`>= 2.5 mm` per IMD standard), total/mean/max rainfall, and outputs `district_seasonal_rainfall.parquet` + `rainfall_coverage_audit.csv`. |

### 4.3 NASA POWER Weather (`scripts/NASA_POWER/`)
| Script | Purpose |
| :--- | :--- |
| `NASA_POWER_download.py` | Fetches daily `AG` community data (`19900101`–`20151231`) from the NASA POWER API with retry/backoff, caching JSON responses to `data/raw/NASA_POWER/json/`. |
| `NASA_POWER_JSON_TO_CSV.py` & `inspect_nasa_power.py` | Converts cached JSONs to `nasa_power_daily.csv` and inspects data quality. |
| `extract_district_daily_nasa.py` | Spatially maps NASA POWER coordinates to `icrisat_approved_boundaries.geojson` (with `cKDTree` fallback), filters invalid `-900` fill values to `NaN`, and outputs `district_daily_nasa.parquet`. |
| `aggregate_seasonal_nasa.py` | Aggregates daily NASA weather to seasonal metrics and merges with `icrisat_with_imd_seasonal.parquet` to produce `icrisat_with_climate_seasonal.parquet`. |

### 4.4 Merging & Model Feature Engineering (`scripts/ICRISAT/`)
| Script | Purpose |
| :--- | :--- |
| `join_imd_icrisat.py` | Normalizes state/district keys and joins `district_seasonal_rainfall.parquet` onto ICRISAT data (pivoting seasons wide if ICRISAT is annual), outputting `icrisat_with_imd_seasonal.parquet` and `icrisat_imd_unmatched_audit.csv`. |
| `audit_climate_merged.py` | Audits non-null coverage and compares IMD vs. NASA POWER seasonal precipitation (correlation, bias, RMSE). |
| `build_model_features.py` | Computes derived thermal/moisture features (`nasa_diurnal_range_abs`, `nasa_diurnal_range_mean`, `nasa_rain_temp_ratio`, `nasa_intensity_per_rain_day`) and district-season climatology anomalies (`_clim_mean`, `_anom_abs`, `_anom_z`) for key climate predictors, saving `icrisat_model_features.parquet`. |

---

## 5. Combined Dataset Results

The final combined dataset (`combined dataset/data/icrisat_imd_nasa_final_dataset.parquet`, summarized in `combined dataset/text/dataset_summary.txt`) has the following profile:

- **Dimensions**: **29,235 rows** × **147 columns**
- **Temporal Coverage**: **1990 – 2015**
- **Spatial Coverage**: **378 unique districts** across **19 states**
- **Climate Features**: **9 IMD** columns + **30 NASA POWER** columns (0.0% missingness on core seasonal IMD and NASA aggregates)

### 5.1 Crop Yield Coverage & Summary Statistics
| Crop Yield Target (`Kg per ha`) | Non-Null Rows | Coverage | Mean | Median | Std Dev |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `RICE YIELD (Kg per ha)` | 29,157 | 99.7% | 1,808.0 | 1,771.0 | 1,055.4 |
| `PEARL MILLET YIELD (Kg per ha)` | 28,083 | 96.1% | 622.6 | 499.0 | 691.9 |
| `CHICKPEA YIELD (Kg per ha)` | 29,121 | 99.6% | 685.4 | 714.0 | 450.5 |
| `GROUNDNUT YIELD (Kg per ha)` | 28,620 | 97.9% | 780.1 | 804.0 | 717.2 |
| `SUGARCANE YIELD (Kg per ha)` | 28,536 | 97.6% | 4,459.6 | 4,678.0 | 3,241.7 |

### 5.2 Key Climate Summary Statistics (All 29,235 rows non-null)
| Feature | Mean | Min | Max |
| :--- | :---: | :---: | :---: |
| `imd_total_rainfall_mm_kharif` | 884.16 mm | 13.66 mm | 4,719.55 mm |
| `imd_total_rainfall_mm_rabi` | 146.51 mm | 0.00 mm | 1,696.93 mm |
| `imd_total_rainfall_mm_summer` | 110.31 mm | 0.00 mm | 1,378.75 mm |
| `nasa_precip_total_mm` | 351.76 mm | 0.00 mm | 4,152.93 mm |
| `nasa_t2m_mean` | 25.86 °C | -15.10 °C | 36.80 °C |
| `nasa_t2m_max_abs` | 39.87 °C | 0.67 °C | 50.43 °C |
| `nasa_solar_mean` | 18.95 | 10.56 | 26.44 |

### 5.3 Missingness Highlights (`column_missingness.csv`)
- **0.0% missing**: Core identifiers (`State Code`, `Dist Code`, `State Name`, `Dist Name`, `Year`, `season_key`), all 9 IMD seasonal rainfall columns, and core NASA POWER seasonal & anomaly columns.
- **Low missingness (< 6%)**: Derived NASA ratios (`nasa_rain_temp_ratio` 0.73%, `nasa_intensity_per_rain_day` 3.68%), `nasa_hot_days_35c_anom_z` (2.67%), crop yields/areas/production (0.25%–3.94%), fertilizer consumption (~1.44%), and ICRISAT windspeed columns (5.87%).
- **Higher missingness**: `GROSS IRRIGATED AREA (1000 ha)` (14.68%) and `TOTAL AGRICULTURAL LABOUR POPULATION (1000 Number)` (88.61%).

### 5.4 Top Feature Correlations with Crop Yields
- **Rice**: `RICE PRODUCTION` (+0.521), `NITROGEN CONSUMPTION` (+0.382), `TOTAL FERTILISER CONSUMPTION` (+0.350), `SUGARCANE YIELD` (+0.341), `Autumn OCT-DEC PERCIPITATION` (+0.336)
- **Pearl Millet**: `nasa_hot_days_35c_clim_mean` (+0.409), `JUNE MAXIMUM TEMPERATURE` (+0.356), `Rainy JUN-SEP MAXIMUM TEMPERATURE` (+0.351)
- **Chickpea**: `MAY MAXIMUM TEMPERATURE` (+0.367), `JUNE MAXIMUM TEMPERATURE` (+0.353), `nasa_hot_days_35c_clim_mean` (+0.326)
- **Groundnut**: `nasa_solar_mean_clim_mean` (+0.414), `JUNE WINDSPEED` (+0.361), `Rainy JUN-SEP WINDSPEED` (+0.350)
- **Sugarcane**: `TOTAL FERTILISER CONSUMPTION` (+0.367), `POTASH CONSUMPTION` (+0.356), `RICE YIELD` (+0.341)

---

## 6. Downstream Modeling & Deliverables (Per Project Guide)

To complete the **Yield Stability Segmentation** deliverables:
1. **District-Level Aggregation & Scaling**: Aggregate yield stability metrics (mean yield, detrended yield CV, yield trend slope) and climate sensitivity metrics (rainfall mean/CV, temperature mean, rainfall-yield correlation, drought-year yield drop) per district, then apply `StandardScaler(withMean=True, withStd=True)`.
2. **K-Means Clustering (Spark MLlib)**: Fit `KMeans(k=k, seed=42)` for `k = 2..10`, evaluating both **WSSSE (Elbow)** and **Silhouette Score (`ClusteringEvaluator`)**.
3. **Cluster Profiling & Recommendations**: Inspect cluster centers to assign interpretable labels (e.g., *High yield, stable*, *High yield, volatile*, *Low yield, rainfall-dependent*, *Low yield, stable*) and map each profile to actionable recommendations for agriculture departments and FPOs.
