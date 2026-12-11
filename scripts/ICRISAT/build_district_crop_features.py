from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(".")
IN_PATH = BASE / "combined dataset/data/icrisat_crop_season_final_v1.parquet"
OUT_PARQUET = BASE / "combined dataset/data/icrisat_district_crop_features_v1.parquet"
OUT_DICT = BASE / "combined dataset/text/v1_features_data_dictionary.csv"

FEATURE_COLS = [
    "mean_yield",
    "detrended_yield_cv",
    "yield_trend_slope",
    "worst_year_drop_pct",
    "rain_mean",
    "rain_cv",
    "temp_mean",
    "hot_days_mean",
    "solar_mean",
    "rain_yield_corr",
    "drought_year_yield_drop",
]


def compute_district_crop_features(g: pd.DataFrame) -> pd.Series:
    g = g.sort_values("Agricultural Year")
    years = g["Agricultural Year"].to_numpy(dtype=float)
    y = g["Yield (Kg per ha)"].to_numpy(dtype=float)
    rain = g["imd_total_rainfall_mm"].to_numpy(dtype=float)
    temp = g["nasa_t2m_mean"].to_numpy(dtype=float)
    hot = g["nasa_hot_days_35c"].to_numpy(dtype=float)
    solar = g["nasa_solar_mean"].to_numpy(dtype=float)

    mean_y = float(np.mean(y))
    slope, intercept = np.polyfit(years, y, 1)
    resid = y - (slope * years + intercept)
    detrended_cv = float(np.std(resid, ddof=1) / mean_y) if mean_y > 0 else 0.0
    worst_drop = float(np.min(resid) / mean_y) if mean_y > 0 else 0.0

    rain_mean = float(np.mean(rain))
    rain_cv = float(np.std(rain, ddof=1) / rain_mean) if rain_mean > 0 else 0.0
    temp_mean = float(np.mean(temp))
    hot_mean = float(np.mean(hot))
    solar_mean = float(np.mean(solar))

    rain_anom = rain - rain_mean
    if np.std(resid) > 0 and np.std(rain_anom) > 0:
        ry_corr = float(np.corrcoef(resid, rain_anom)[0, 1])
    else:
        ry_corr = 0.0

    q25 = np.percentile(rain, 25)
    drought_mask = rain <= q25
    drought_drop = float(np.mean(resid[drought_mask]) / mean_y) if np.any(drought_mask) and mean_y > 0 else 0.0

    return pd.Series({
        "n_years": int(len(g)),
        "mean_yield": mean_y,
        "detrended_yield_cv": detrended_cv,
        "yield_trend_slope": float(slope),
        "worst_year_drop_pct": worst_drop,
        "rain_mean": rain_mean,
        "rain_cv": rain_cv,
        "temp_mean": temp_mean,
        "hot_days_mean": hot_mean,
        "solar_mean": solar_mean,
        "rain_yield_corr": ry_corr,
        "drought_year_yield_drop": drought_drop,
    })


def main() -> None:
    OUT_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(IN_PATH)

    feat = (
        df.groupby(["State Code", "Dist Code", "State Name", "Dist Name", "Crop", "Season"], as_index=False)
        .apply(compute_district_crop_features, include_groups=False)
    )

    # Validate no nulls or infinities
    n_nulls = int(feat[FEATURE_COLS].isna().sum().sum())
    n_infs = int(np.isinf(feat[FEATURE_COLS].to_numpy()).sum())
    assert n_nulls == 0, f"Found {n_nulls} nulls in features!"
    assert n_infs == 0, f"Found {n_infs} infs in features!"
    assert (feat["n_years"] >= 18).all(), "Found district-crop with <18 years!"

    feat.to_parquet(OUT_PARQUET, index=False)
    print(f"Saved {len(feat):,} district-crop feature rows -> {OUT_PARQUET}")
    print("\nCounts per crop:")
    print(feat["Crop"].value_counts().to_string())

    rice = feat[feat["Crop"] == "RICE"][FEATURE_COLS]
    corr = rice.corr().round(2)
    print("\n=== RICE FEATURE CORRELATION MATRIX ===")
    print(corr.to_string())

    # Flag pairs > 0.85
    high_pairs = []
    cols = corr.columns
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            if abs(corr.iloc[i, j]) > 0.85:
                high_pairs.append((cols[i], cols[j], float(corr.iloc[i, j])))
    print("\nHigh-correlation pairs (|r| > 0.85) in RICE:", high_pairs)

    dict_rows = [
        ("State Code", "ICRISAT State identifier", "integer", "ICRISAT"),
        ("Dist Code", "ICRISAT District identifier", "integer", "ICRISAT"),
        ("State Name", "State name", "string", "ICRISAT"),
        ("Dist Name", "District name", "string", "ICRISAT"),
        ("Crop", "Crop name", "string", "ICRISAT"),
        ("Season", "Crop growing season", "string", "config"),
        ("n_years", "Number of valid years (>= 18)", "years", "Reference"),
        ("mean_yield", "Mean crop yield over valid years", "Kg/ha", "ICRISAT"),
        ("detrended_yield_cv", "Std of linear-detrended yield residuals / mean_yield", "ratio", "ICRISAT"),
        ("yield_trend_slope", "Linear yield trend slope", "Kg/ha/yr", "ICRISAT"),
        ("worst_year_drop_pct", "Minimum yield residual / mean_yield", "ratio", "ICRISAT"),
        ("rain_mean", "Mean seasonal rainfall", "mm", "IMD"),
        ("rain_cv", "Coefficient of variation of seasonal rainfall", "ratio", "IMD"),
        ("temp_mean", "Mean seasonal 2m air temperature", "deg C", "NASA POWER"),
        ("hot_days_mean", "Mean seasonal count of days >= 35 C", "days", "NASA POWER"),
        ("solar_mean", "Mean seasonal solar irradiance", "MJ/m2/day", "NASA POWER"),
        ("rain_yield_corr", "Within-district corr(detrended yield, rainfall anomaly)", "r", "ICRISAT + IMD"),
        ("drought_year_yield_drop", "Mean yield residual in driest 25% years / mean_yield", "ratio", "ICRISAT + IMD"),
    ]
    pd.DataFrame(dict_rows, columns=["column", "meaning", "unit", "source"]).to_csv(OUT_DICT, index=False)


if __name__ == "__main__":
    main()
