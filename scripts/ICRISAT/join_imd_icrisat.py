from pathlib import Path
import re
import pandas as pd

BASE = Path(".")
SEASONAL_RAIN_PATH = BASE / "data/processed/IMD/district_seasonal_rainfall.parquet"
ICRISAT_CLEAN_PATH = BASE / "data/processed/ICRISAT/icrisat_cleaned"
ICRISAT_FEAT_PATH = BASE / "data/processed/ICRISAT/district_features"
OUT_JOINED = BASE / "data/processed/ICRISAT/icrisat_with_imd_seasonal.parquet"
OUT_UNMATCHED = BASE / "data/processed/ICRISAT/icrisat_imd_unmatched_audit.csv"


def norm(val: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(val).lower())


def find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    cols_lower = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    return None


def main() -> None:
    OUT_JOINED.parent.mkdir(parents=True, exist_ok=True)

    rain = pd.read_parquet(SEASONAL_RAIN_PATH)
    rain["state_key"] = rain["ICRISAT_State"].apply(norm)
    rain["district_key"] = rain["ICRISAT_District"].apply(norm)
    rain["year_int"] = pd.to_numeric(rain["year"], errors="coerce").astype("Int64")
    rain["season_key"] = rain["season"].astype(str).str.strip().str.lower()

    source_path = ICRISAT_CLEAN_PATH if ICRISAT_CLEAN_PATH.exists() else ICRISAT_FEAT_PATH
    icr = pd.read_parquet(source_path)

    state_col = find_col(icr, ["State Name", "state_name", "ICRISAT_State", "state"])
    dist_col = find_col(icr, ["Dist Name", "district", "ICRISAT_District", "district_name"])
    year_col = find_col(icr, ["Year", "year", "crop_year"])
    season_col = find_col(icr, ["Season", "season"])

    if not state_col or not dist_col or not year_col:
        raise KeyError(f"Could not identify state/district/year columns in {source_path}. Columns: {list(icr.columns)}")

    icr["state_key"] = icr[state_col].apply(norm)
    icr["district_key"] = icr[dist_col].apply(norm)
    icr["year_int"] = pd.to_numeric(icr[year_col], errors="coerce").astype("Int64")

    rain_cols = [
        "state_key",
        "district_key",
        "year_int",
        "days_in_season",
        "valid_days",
        "rain_days_2_5mm",
        "total_rainfall_mm",
        "mean_daily_rainfall_mm",
        "max_daily_rainfall_mm",
    ]

    if season_col:
        icr["season_key"] = icr[season_col].astype(str).str.strip().str.lower()
        rain_cols.append("season_key")
        join_keys = ["state_key", "district_key", "year_int", "season_key"]
    else:
        # Fallback if the ICRISAT table is annual (one row per district-year): pivot seasons wide
        piv = rain.pivot_table(
            index=["state_key", "district_key", "year_int"],
            columns="season_key",
            values=["total_rainfall_mm", "rain_days_2_5mm", "max_daily_rainfall_mm"],
            aggfunc="first",
        )
        piv.columns = [f"imd_{metric}_{szn}" for metric, szn in piv.columns]
        piv = piv.reset_index()

        merged = icr.merge(piv, on=["state_key", "district_key", "year_int"], how="left", indicator=True)
        matched = merged[merged["_merge"] == "both"].drop(columns=["_merge", "state_key", "district_key", "year_int"])
        unmatched = merged[merged["_merge"] != "both"]

        matched.to_parquet(OUT_JOINED, index=False)
        unmatched.groupby([state_col, dist_col, year_col], dropna=False).size().reset_index(name="rows").to_csv(
            OUT_UNMATCHED, index=False
        )
        print(f"Source: {source_path}")
        print(f"Matched rows: {len(matched):,} / {len(icr):,} ({len(matched)/max(len(icr),1)*100:.1f}%)")
        print(f"Saved -> {OUT_JOINED}")
        return

    rain_sub = rain[rain_cols].rename(
        columns={
            "days_in_season": "imd_days_in_season",
            "valid_days": "imd_valid_days",
            "rain_days_2_5mm": "imd_rain_days_2_5mm",
            "total_rainfall_mm": "imd_total_rainfall_mm",
            "mean_daily_rainfall_mm": "imd_mean_daily_rainfall_mm",
            "max_daily_rainfall_mm": "imd_max_daily_rainfall_mm",
        }
    )

    merged = icr.merge(rain_sub, on=join_keys, how="left", indicator=True)
    matched = merged[merged["_merge"] == "both"].drop(
        columns=["_merge", "state_key", "district_key", "year_int", "season_key"]
    )
    unmatched = merged[merged["_merge"] != "both"]

    matched.to_parquet(OUT_JOINED, index=False)
    audit_cols = [c for c in [state_col, dist_col, year_col, season_col] if c]
    unmatched.groupby(audit_cols, dropna=False).size().reset_index(name="rows").to_csv(
        OUT_UNMATCHED, index=False
    )

    print(f"Source: {source_path}")
    print(f"Matched rows: {len(matched):,} / {len(icr):,} ({len(matched)/max(len(icr),1)*100:.1f}%)")
    print(f"Unmatched rows: {len(unmatched):,} (audit saved -> {OUT_UNMATCHED})")
    print(f"Saved joined dataset -> {OUT_JOINED}")


if __name__ == "__main__":
    main()