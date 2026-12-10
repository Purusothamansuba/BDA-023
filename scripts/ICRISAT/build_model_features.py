from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(".")
IN_PATH = BASE / "data/processed/ICRISAT/icrisat_with_climate_seasonal.parquet"
OUT_PATH = BASE / "data/processed/ICRISAT/icrisat_model_features.parquet"

YIELD_COLS = [
    "RICE YIELD (Kg per ha)",
    "PEARL MILLET YIELD (Kg per ha)",
    "CHICKPEA YIELD (Kg per ha)",
    "GROUNDNUT YIELD (Kg per ha)",
    "SUGARCANE YIELD (Kg per ha)",
]


def add_anomaly_features(df: pd.DataFrame, col: str, group_cols: list[str]) -> pd.DataFrame:
    grp = df.groupby(group_cols, dropna=False)[col]
    mean_s = grp.transform("mean")
    std_s = grp.transform("std").replace(0, np.nan)

    df[f"{col}_clim_mean"] = mean_s
    df[f"{col}_anom_abs"] = df[col] - mean_s
    df[f"{col}_anom_z"] = (df[col] - mean_s) / std_s
    return df


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(IN_PATH)

    imd_cols = [c for c in df.columns if "imd" in c.lower() or "rainfall" in c.lower()]
    print("IMD / rainfall columns found:", imd_cols)
    for c in imd_cols:
        print(f"  {c}: {df[c].notna().sum():,} / {len(df):,} non-null")

    # Identify grouping keys for district-season climatology
    state_col = next((c for c in ["State Name", "state_name", "ICRISAT_State"] if c in df.columns), None)
    dist_col = next((c for c in ["Dist Name", "district", "ICRISAT_District"] if c in df.columns), None)
    season_col = next((c for c in ["Season", "season"] if c in df.columns), None)

    group_cols = [c for c in [state_col, dist_col, season_col] if c is not None]

    # 1. Thermal & moisture derived features
    if "nasa_t2m_max_abs" in df.columns and "nasa_t2m_min_abs" in df.columns:
        df["nasa_diurnal_range_abs"] = df["nasa_t2m_max_abs"] - df["nasa_t2m_min_abs"]
    if "nasa_t2m_max_mean" in df.columns and "nasa_t2m_min_mean" in df.columns:
        df["nasa_diurnal_range_mean"] = df["nasa_t2m_max_mean"] - df["nasa_t2m_min_mean"]
    if "nasa_precip_total_mm" in df.columns and "nasa_t2m_mean" in df.columns:
        denom = df["nasa_t2m_mean"].where(df["nasa_t2m_mean"] > 0.5, np.nan)
        df["nasa_rain_temp_ratio"] = df["nasa_precip_total_mm"] / denom
    if "nasa_rain_days_2_5mm" in df.columns and "nasa_precip_total_mm" in df.columns:
        rd = df["nasa_rain_days_2_5mm"].where(df["nasa_rain_days_2_5mm"] > 0, np.nan)
        df["nasa_intensity_per_rain_day"] = df["nasa_precip_total_mm"] / rd

    # 2. District-seasonal anomalies for key climate predictors
    anom_targets = [
        c
        for c in [
            "nasa_precip_total_mm",
            "nasa_t2m_mean",
            "nasa_t2m_max_mean",
            "nasa_solar_mean",
            "nasa_hot_days_35c",
            "imd_total_rainfall_mm",
        ]
        if c in df.columns
    ]

    if group_cols:
        for col in anom_targets:
            df = add_anomaly_features(df, col, group_cols)

    # 3. Yield availability summary
    present_yields = [c for c in YIELD_COLS if c in df.columns]
    for yc in present_yields:
        print(f"  {yc}: {df[yc].notna().sum():,} non-null rows")

    df.to_parquet(OUT_PATH, index=False)
    print(f"\nSaved {len(df):,} rows x {df.shape[1]} cols -> {OUT_PATH}")


if __name__ == "__main__":
    main()