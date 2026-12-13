# Data Dictionary — BDA-023

Key datasets and core columns (see `main/docs/dictionaries/` for full CSV dictionaries):

## 1. `icrisat_district_crop_features_v1.parquet`
| Column | Type | Description |
| :--- | :--- | :--- |
| `State Code`, `Dist Code` | `int` | ICRISAT state and district identifiers |
| `State Name`, `Dist Name` | `string` | State and district names |
| `Crop` | `string` | Target crop (`RICE`, `CHICKPEA`, `GROUNDNUT`, `PEARL MILLET`, `SUGARCANE`) |
| `mean_yield` | `float` | Mean crop yield (Kg per ha) over 1990–2015 |
| `detrended_yield_cv` | `float` | Coefficient of variation of detrended yield (lower = more stable) |
| `rain_mean`, `rain_cv` | `float` | Mean and CV of seasonal IMD rainfall (mm) |
| `temp_mean`, `solar_mean` | `float` | Mean NASA POWER temperature (°C) and solar radiation |
| `rain_yield_corr` | `float` | Pearson correlation between seasonal rainfall and yield |
| `drought_year_yield_drop` | `float` | Relative yield drop during drought years |

## 2. `icrisat_crop_season_final_v1.parquet`
| Column | Type | Description |
| :--- | :--- | :--- |
| `Agricultural Year` | `int` | Year (1990–2015) |
| `Yield (Kg per ha)` | `float` | Annual crop yield |
| `imd_total_rainfall_mm` | `float` | Seasonal IMD rainfall (mm) |
| `nasa_t2m_mean` | `float` | Mean 2m air temperature (°C) |
| `nasa_solar_mean` | `float` | Mean all-sky surface shortwave downward irradiance |
