from pathlib import Path
import importlib.util
import re
import numpy as np
import pandas as pd

BASE = Path(".")
NASA_DAILY_PATH = BASE / "data/processed/NASA_POWER/district_daily_nasa.parquet"
SEASON_CFG_PATH = BASE / "config/season_config.py"
ICRISAT_IMD_PATH = BASE / "data/processed/ICRISAT/icrisat_with_imd_seasonal.parquet"

OUT_NASA_SEASONAL = BASE / "data/processed/NASA_POWER/district_seasonal_nasa.parquet"
OUT_MERGED = BASE / "data/processed/ICRISAT/icrisat_with_climate_seasonal.parquet"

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


def norm(val: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(val).lower())


def find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    cols_lower = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    return None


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
    for attr in ("MONTH_TO_SEASON", "month_to_season"):
        if cfg is not None and hasattr(cfg, attr) and isinstance(getattr(cfg, attr), dict):
            return months.map(getattr(cfg, attr)).fillna("other")
    return months.map(DEFAULT_MONTH_TO_SEASON)


def main() -> None:
    OUT_NASA_SEASONAL.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(NASA_DAILY_PATH)
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year
    cfg = load_season_config(SEASON_CFG_PATH)
    df["season"] = assign_season(df, cfg)
    df["year"] = np.where(
        (df["season"] == "rabi") & (df["date"].dt.month.isin([1, 2, 3])),
        df["date"].dt.year - 1,
        df["date"].dt.year,
    )

    # Agronomic heat/precipitation indicators
    if "T2M_MAX" in df.columns:
        df["hot_day_35c"] = df["T2M_MAX"] >= 35.0
    if "PRECTOTCORR" in df.columns:
        df["nasa_rain_day_2_5mm"] = df["PRECTOTCORR"] >= 2.5

    agg_spec = {}
    if "T2M" in df.columns:
        agg_spec["nasa_t2m_mean"] = ("T2M", "mean")
    if "T2M_MAX" in df.columns:
        agg_spec["nasa_t2m_max_mean"] = ("T2M_MAX", "mean")
        agg_spec["nasa_t2m_max_abs"] = ("T2M_MAX", "max")
        agg_spec["nasa_hot_days_35c"] = ("hot_day_35c", "sum")
    if "T2M_MIN" in df.columns:
        agg_spec["nasa_t2m_min_mean"] = ("T2M_MIN", "mean")
        agg_spec["nasa_t2m_min_abs"] = ("T2M_MIN", "min")
    if "ALLSKY_SFC_SW_DWN" in df.columns:
        agg_spec["nasa_solar_mean"] = ("ALLSKY_SFC_SW_DWN", "mean")
        agg_spec["nasa_solar_sum"] = ("ALLSKY_SFC_SW_DWN", lambda s: float(np.nansum(s)) if np.isfinite(s).any() else np.nan)
    if "PRECTOTCORR" in df.columns:
        agg_spec["nasa_precip_total_mm"] = ("PRECTOTCORR", lambda s: float(np.nansum(s)) if np.isfinite(s).any() else np.nan)
        agg_spec["nasa_precip_mean_daily_mm"] = ("PRECTOTCORR", "mean")
        agg_spec["nasa_rain_days_2_5mm"] = ("nasa_rain_day_2_5mm", "sum")

    seasonal = (
        df.groupby(["ICRISAT_State", "ICRISAT_District", "NWIC_Codes", "year", "season"], as_index=False)
        .agg(**agg_spec)
    )
    seasonal.to_parquet(OUT_NASA_SEASONAL, index=False)
    print(f"Saved {len(seasonal):,} seasonal NASA POWER rows -> {OUT_NASA_SEASONAL}")

    if ICRISAT_IMD_PATH.exists():
        icr = pd.read_parquet(ICRISAT_IMD_PATH)
        state_col = find_col(icr, ["State Name", "state_name", "ICRISAT_State", "state"])
        dist_col = find_col(icr, ["Dist Name", "district", "ICRISAT_District", "district_name"])
        year_col = find_col(icr, ["Year", "year", "crop_year"])
        season_col = find_col(icr, ["Season", "season"])

        if state_col and dist_col and year_col:
            icr["state_key"] = icr[state_col].apply(norm)
            icr["district_key"] = icr[dist_col].apply(norm)
            icr["year_int"] = pd.to_numeric(icr[year_col], errors="coerce").astype("Int64")

            nasa_j = seasonal.copy()
            nasa_j["state_key"] = nasa_j["ICRISAT_State"].apply(norm)
            nasa_j["district_key"] = nasa_j["ICRISAT_District"].apply(norm)
            nasa_j["year_int"] = pd.to_numeric(nasa_j["year"], errors="coerce").astype("Int64")
            nasa_j["season_key"] = nasa_j["season"].astype(str).str.strip().str.lower()

            drop_meta = ["ICRISAT_State", "ICRISAT_District", "NWIC_Codes", "year", "season"]
            nasa_j = nasa_j.drop(columns=[c for c in drop_meta if c in nasa_j.columns])

            if season_col:
                icr["season_key"] = icr[season_col].astype(str).str.strip().str.lower()
                join_cols = ["state_key", "district_key", "year_int", "season_key"]
            else:
                join_cols = ["state_key", "district_key", "year_int"]

            merged = icr.merge(nasa_j, on=join_cols, how="left").drop(
                columns=[c for c in ["state_key", "district_key", "year_int", "season_key"] if c in icr.columns]
            )
            merged.to_parquet(OUT_MERGED, index=False)
            print(f"Saved merged dataset ({len(merged):,} rows, {merged.shape[1]} cols) -> {OUT_MERGED}")


if __name__ == "__main__":
    main()