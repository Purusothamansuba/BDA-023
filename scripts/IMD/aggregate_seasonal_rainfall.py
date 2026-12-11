from pathlib import Path
import importlib.util
import numpy as np
import pandas as pd

BASE = Path(".")
RAIN_PATH = BASE / "data/processed/IMD/district_daily_rainfall.parquet"
SEASON_CFG_PATH = BASE / "config/season_config.py"
OUT_SEASONAL = BASE / "data/processed/IMD/district_seasonal_rainfall.parquet"
OUT_AUDIT = BASE / "data/processed/IMD/rainfall_coverage_audit.csv"

# Default Indian agricultural seasons (month -> season) if config/season_config.py uses another structure
DEFAULT_MONTH_TO_SEASON = {
    1: "rabi",
    2: "rabi",
    3: "summer",
    4: "summer",
    5: "summer",
    6: "kharif",
    7: "kharif",
    8: "kharif",
    9: "kharif",
    10: "rabi",
    11: "rabi",
    12: "rabi",
}


def load_season_config(path: Path):
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location("season_config", path)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def assign_season(df: pd.DataFrame, cfg) -> pd.Series:
    months = df["date"].dt.month
    # If config exposes a month-to-season dict, use it; otherwise fall back to DEFAULT_MONTH_TO_SEASON
    for attr in ("MONTH_TO_SEASON", "month_to_season"):
        if cfg is not None and hasattr(cfg, attr) and isinstance(getattr(cfg, attr), dict):
            mapping = getattr(cfg, attr)
            return months.map(mapping).fillna("other")
    return months.map(DEFAULT_MONTH_TO_SEASON)


def main() -> None:
    OUT_SEASONAL.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(RAIN_PATH)
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year

    cfg = load_season_config(SEASON_CFG_PATH)
    df["season"] = assign_season(df, cfg)
    df["year"] = np.where(
        (df["season"] == "rabi") & (df["date"].dt.month.isin([1, 2, 3])),
        df["date"].dt.year - 1,
        df["date"].dt.year,
    )
    df["is_rain_day"] = df["rainfall_mm"] >= 2.5  # IMD rainy-day standard (>= 2.5 mm)

    # 1. Audit coverage per district and year
    audit = (
        df.groupby(["ICRISAT_State", "ICRISAT_District", "year"], as_index=False)
        .agg(
            total_days=("rainfall_mm", "size"),
            valid_days=("rainfall_mm", lambda s: int(np.isfinite(s).sum())),
            missing_days=("rainfall_mm", lambda s: int((~np.isfinite(s)).sum())),
            annual_rain_mm=("rainfall_mm", lambda s: float(np.nansum(s)) if np.isfinite(s).any() else np.nan),
        )
    )
    audit["valid_pct"] = (audit["valid_days"] / audit["total_days"] * 100.0).round(2)
    audit.to_csv(OUT_AUDIT, index=False)

    # 2. Seasonal aggregation per district, agricultural/calendar year, and season
    seasonal = (
        df.groupby(["ICRISAT_State", "ICRISAT_District", "NWIC_Codes", "year", "season"], as_index=False)
        .agg(
            days_in_season=("rainfall_mm", "size"),
            valid_days=("rainfall_mm", lambda s: int(np.isfinite(s).sum())),
            rain_days_2_5mm=("is_rain_day", "sum"),
            total_rainfall_mm=("rainfall_mm", lambda s: float(np.nansum(s)) if np.isfinite(s).any() else np.nan),
            mean_daily_rainfall_mm=("rainfall_mm", "mean"),
            max_daily_rainfall_mm=("rainfall_mm", "max"),
        )
    )
    seasonal.to_parquet(OUT_SEASONAL, index=False)

    low_cov = audit[audit["valid_pct"] < 95.0]
    print(f"Saved {len(seasonal):,} seasonal rows -> {OUT_SEASONAL}")
    print(f"Saved {len(audit):,} district-year audit rows -> {OUT_AUDIT}")
    print(f"District-years with <95% valid rainfall days: {len(low_cov)}")


if __name__ == "__main__":
    main()