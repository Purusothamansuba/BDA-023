from pathlib import Path
import numpy as np
import pandas as pd

PATH = Path("data/processed/ICRISAT/icrisat_with_climate_seasonal.parquet")


def main() -> None:
    df = pd.read_parquet(PATH)
    print(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} cols")

    imd_col = "imd_total_rainfall_mm"
    nasa_rain_col = "nasa_precip_total_mm"
    nasa_temp_col = "nasa_t2m_mean"

    for col in [imd_col, nasa_rain_col, nasa_temp_col]:
        if col in df.columns:
            non_null = df[col].notna().sum()
            print(f"  {col}: {non_null:,} / {len(df):,} non-null ({non_null / len(df) * 100:.1f}%)")

    if imd_col in df.columns and nasa_rain_col in df.columns:
        pair = df[[imd_col, nasa_rain_col]].dropna()
        if not pair.empty:
            diff = pair[nasa_rain_col] - pair[imd_col]
            corr = pair[imd_col].corr(pair[nasa_rain_col])
            bias = float(diff.mean())
            rmse = float(np.sqrt(np.mean(diff ** 2)))
            print(f"\nIMD vs NASA seasonal precip (n={len(pair):,}): corr={corr:.4f}, bias={bias:.2f} mm, rmse={rmse:.2f} mm")

    yield_cols = [c for c in df.columns if "YIELD" in c.upper()]
    print(f"\nYield columns ({len(yield_cols)}): {yield_cols}")


if __name__ == "__main__":
    main()