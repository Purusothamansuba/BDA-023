from pathlib import Path
import re
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path("config").resolve()))
from season_config import START_YEAR, END_YEAR, MONTH_TO_SEASON, EXPECTED_SEASON_DAYS

BASE = Path(".")
ICRISAT_CLEAN_PATH = BASE / "data/processed/ICRISAT/icrisat_cleaned"
IMD_DAILY_PATH = BASE / "data/processed/IMD/district_daily_rainfall.parquet"
NASA_DAILY_PATH = BASE / "data/processed/NASA_POWER/district_daily_nasa.parquet"
STATUS_PATH = BASE / "data/processed/district_mapping/district_match_status.csv"

OUT_MASTER = BASE / "combined dataset/data/icrisat_imd_nasa_master_v1.parquet"
OUT_DICT = BASE / "combined dataset/text/master_v1_data_dictionary.csv"
OUT_REPORT = BASE / "combined dataset/text/master_v1_build_report.txt"

KEY_COLS = ["State Code", "Dist Code", "State Name", "Dist Name", "Year"]
WX_KEYWORDS = ("TEMPERATURE", "PERCIPITATION", "PRECIPITATION", "EVAPOTRANSPIRATION", "WINDSPEED")
BLOCK_EXPECTED = {**EXPECTED_SEASON_DAYS, "annual": 365}


def norm(val: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(val).lower())


def add_anomalies(df: pd.DataFrame, col: str) -> pd.DataFrame:
    grp = df.groupby(["state_key", "district_key"])[col]
    m = grp.transform("mean")
    s = grp.transform("std").replace(0, np.nan)
    df[f"{col}_clim_mean"] = m
    df[f"{col}_anom_abs"] = df[col] - m
    df[f"{col}_anom_z"] = (df[col] - m) / s
    return df


def aggregate_imd_wide() -> pd.DataFrame:
    imd = pd.read_parquet(IMD_DAILY_PATH)
    imd["date"] = pd.to_datetime(imd["date"])
    imd["state_key"] = imd["ICRISAT_State"].apply(norm)
    imd["district_key"] = imd["ICRISAT_District"].apply(norm)
    imd["month"] = imd["date"].dt.month
    imd["cal_year"] = imd["date"].dt.year
    imd["season"] = imd["month"].map(MONTH_TO_SEASON)
    imd["ag_year"] = np.where((imd["season"] == "rabi") & (imd["month"].isin([1, 2, 3])), imd["cal_year"] - 1, imd["cal_year"])
    imd["is_rain_day"] = (imd["rainfall_mm"] >= 2.5).astype(float)

    # Seasonal blocks (kharif, rabi, summer)
    s_agg = (
        imd.groupby(["state_key", "district_key", "ag_year", "season"], as_index=False)
        .agg(
            rain_total=("rainfall_mm", "sum"),
            rain_mean_daily=("rainfall_mm", "mean"),
            rain_max_daily=("rainfall_mm", "max"),
            rain_days_2_5mm=("is_rain_day", "sum"),
            valid_days=("rainfall_mm", lambda s: int(s.notna().sum())),
        )
    )
    s_agg = s_agg[(s_agg["ag_year"] >= START_YEAR) & (s_agg["ag_year"] <= END_YEAR)]

    # Annual block (Jan-Dec of cal_year)
    a_agg = (
        imd.groupby(["state_key", "district_key", "cal_year"], as_index=False)
        .agg(
            rain_total=("rainfall_mm", "sum"),
            rain_mean_daily=("rainfall_mm", "mean"),
            rain_max_daily=("rainfall_mm", "max"),
            rain_days_2_5mm=("is_rain_day", "sum"),
            valid_days=("rainfall_mm", lambda s: int(s.notna().sum())),
        )
        .rename(columns={"cal_year": "ag_year"})
    )
    a_agg["season"] = "annual"
    a_agg = a_agg[(a_agg["ag_year"] >= START_YEAR) & (a_agg["ag_year"] <= END_YEAR)]

    both = pd.concat([s_agg, a_agg], ignore_index=True)
    both["cov"] = both["valid_days"] / both["season"].map(BLOCK_EXPECTED)

    piv = both.pivot(
        index=["state_key", "district_key", "ag_year"],
        columns="season",
        values=["rain_total", "rain_mean_daily", "rain_max_daily", "rain_days_2_5mm", "cov"],
    )
    new_cols = []
    for metric, blk in piv.columns:
        if metric == "cov":
            new_cols.append(f"flag_imd_cov_{blk}")
        else:
            new_cols.append(f"imd_{metric}_{blk}")
    piv.columns = new_cols
    piv = piv.reset_index().rename(columns={"ag_year": "Year"})

    for blk in ["kharif", "rabi", "summer", "annual"]:
        col = f"imd_rain_total_{blk}"
        if col in piv.columns:
            piv = add_anomalies(piv, col)
    return piv


def aggregate_nasa_wide() -> pd.DataFrame:
    nasa = pd.read_parquet(NASA_DAILY_PATH)
    nasa["date"] = pd.to_datetime(nasa["date"])
    nasa["state_key"] = nasa["ICRISAT_State"].apply(norm)
    nasa["district_key"] = nasa["ICRISAT_District"].apply(norm)
    nasa["month"] = nasa["date"].dt.month
    nasa["cal_year"] = nasa["date"].dt.year
    nasa["season"] = nasa["month"].map(MONTH_TO_SEASON)
    nasa["ag_year"] = np.where((nasa["season"] == "rabi") & (nasa["month"].isin([1, 2, 3])), nasa["cal_year"] - 1, nasa["cal_year"])
    nasa["diurnal"] = nasa["T2M_MAX"] - nasa["T2M_MIN"]
    nasa["hot_35"] = (nasa["T2M_MAX"] >= 35.0).astype(float)

    def agg_block(df_in: pd.DataFrame, yr_col: str) -> pd.DataFrame:
        return df_in.groupby(["state_key", "district_key", yr_col, "season"], as_index=False).agg(
            t2m_mean=("T2M", "mean"),
            t2m_max_mean=("T2M_MAX", "mean"),
            t2m_max_abs=("T2M_MAX", "max"),
            t2m_min_mean=("T2M_MIN", "mean"),
            t2m_min_abs=("T2M_MIN", "min"),
            solar_mean=("ALLSKY_SFC_SW_DWN", "mean"),
            hot_days_35c=("hot_35", "sum"),
            diurnal_range_mean=("diurnal", "mean"),
            precip_total_mm=("PRECTOTCORR", "sum"),
            valid_days=("T2M", lambda s: int(s.notna().sum())),
        )

    s_agg = agg_block(nasa, "ag_year")
    s_agg = s_agg[(s_agg["ag_year"] >= START_YEAR) & (s_agg["ag_year"] <= END_YEAR)]

    nasa_ann = nasa.copy()
    nasa_ann["season"] = "annual"
    a_agg = agg_block(nasa_ann, "cal_year").rename(columns={"cal_year": "ag_year"})
    a_agg = a_agg[(a_agg["ag_year"] >= START_YEAR) & (a_agg["ag_year"] <= END_YEAR)]

    both = pd.concat([s_agg, a_agg], ignore_index=True)
    both["cov"] = both["valid_days"] / both["season"].map(BLOCK_EXPECTED)

    metrics = [
        "t2m_mean", "t2m_max_mean", "t2m_max_abs", "t2m_min_mean", "t2m_min_abs",
        "solar_mean", "hot_days_35c", "diurnal_range_mean", "precip_total_mm", "cov",
    ]
    piv = both.pivot(index=["state_key", "district_key", "ag_year"], columns="season", values=metrics)
    new_cols = []
    for metric, blk in piv.columns:
        if metric == "cov":
            new_cols.append(f"flag_nasa_cov_{blk}")
        else:
            new_cols.append(f"nasa_{metric}_{blk}")
    piv.columns = new_cols
    piv = piv.reset_index().rename(columns={"ag_year": "Year"})

    for blk in ["kharif", "rabi", "summer", "annual"]:
        col = f"nasa_t2m_mean_{blk}"
        if col in piv.columns:
            piv = add_anomalies(piv, col)
    return piv


def main() -> None:
    OUT_MASTER.parent.mkdir(parents=True, exist_ok=True)
    OUT_DICT.parent.mkdir(parents=True, exist_ok=True)

    icr = pd.read_parquet(ICRISAT_CLEAN_PATH)
    n_icr = len(icr)
    assert icr.duplicated(subset=["State Code", "Dist Code", "Year"]).sum() == 0, "ICRISAT cleaned has duplicate keys!"

    # Prefix ICRISAT columns
    rename_map = {}
    for c in icr.columns:
        if c in KEY_COLS:
            continue
        elif any(k in c.upper() for k in WX_KEYWORDS):
            rename_map[c] = f"icrisat_wx_{c}"
        else:
            rename_map[c] = f"icrisat_{c}"
    icr = icr.rename(columns=rename_map)

    # Convert any leftover -1 in numeric non-key columns to NaN
    for c in icr.columns:
        if c not in KEY_COLS and pd.api.types.is_numeric_dtype(icr[c]):
            icr[c] = icr[c].replace(-1, np.nan)

    icr["state_key"] = icr["State Name"].apply(norm)
    icr["district_key"] = icr["Dist Name"].apply(norm)
    icr["Year"] = pd.to_numeric(icr["Year"], errors="coerce").astype(int)

    imd_wide = aggregate_imd_wide()
    nasa_wide = aggregate_nasa_wide()

    master = icr.merge(imd_wide, on=["state_key", "district_key", "Year"], how="left")
    master = master.merge(nasa_wide, on=["state_key", "district_key", "Year"], how="left")

    # Attach match status
    if STATUS_PATH.exists():
        st = pd.read_csv(STATUS_PATH).drop_duplicates(subset=["ICRISAT_State", "ICRISAT_District"])
        st["state_key"] = st["ICRISAT_State"].apply(norm)
        st["district_key"] = st["ICRISAT_District"].apply(norm)
        st = st[["state_key", "district_key", "status", "reason"]].rename(
            columns={"status": "flag_match_status", "reason": "flag_match_reason"}
        )
        master = master.merge(st, on=["state_key", "district_key"], how="left")
    else:
        master["flag_match_status"] = np.where(master["imd_rain_total_kharif"].notna(), "matched", "unmatched")
        master["flag_match_reason"] = "inferred"

    master["flag_has_imd"] = master["imd_rain_total_kharif"].notna()
    master["flag_has_nasa"] = master["nasa_t2m_mean_kharif"].notna()
    master["flag_match_status"] = np.where(master["flag_has_imd"] & master["flag_has_nasa"], "matched", "unmatched")
    master["flag_match_reason"] = np.where(master["flag_has_imd"] & master["flag_has_nasa"], "matched_polygon", "no_boundary_polygon")
    for c in master.columns:
        if c.startswith("flag_imd_cov_") or c.startswith("flag_nasa_cov_"):
            master[c] = master[c].fillna(0.0)
    master["flag_rabi_incomplete"] = (master["flag_imd_cov_rabi"] < 0.95) | (master["flag_nasa_cov_rabi"] < 0.95)

    master = master.drop(columns=["state_key", "district_key"])

    # Assertions
    assert len(master) == n_icr, f"Row count changed! {len(master)} != {n_icr}"
    dups = master.duplicated(subset=["State Code", "Dist Code", "Year"]).sum()
    assert dups == 0, f"Found {dups} duplicate keys in master!"

    master.to_parquet(OUT_MASTER, index=False)

    # Build report & data dictionary
    groups = {
        "Keys": [c for c in master.columns if c in KEY_COLS],
        "ICRISAT Crops/Inputs (icrisat_)": [c for c in master.columns if c.startswith("icrisat_") and not c.startswith("icrisat_wx_")],
        "ICRISAT Weather (icrisat_wx_)": [c for c in master.columns if c.startswith("icrisat_wx_")],
        "IMD Climate (imd_)": [c for c in master.columns if c.startswith("imd_")],
        "NASA Climate (nasa_)": [c for c in master.columns if c.startswith("nasa_")],
        "Quality & Match Flags (flag_)": [c for c in master.columns if c.startswith("flag_")],
    }

    n_tot_dists = master[["State Code", "Dist Code"]].drop_duplicates().shape[0]
    n_matched_dists = master[master["flag_match_status"] == "matched"][["State Code", "Dist Code"]].drop_duplicates().shape[0]
    n_unmatched_dists = n_tot_dists - n_matched_dists

    lines = [
        "ICRISAT + IMD + NASA POWER: MASTER DATASET (v1) BUILD REPORT",
        "=" * 68,
        f"File             : {OUT_MASTER}",
        f"Rows             : {len(master):,} (matches cleaned ICRISAT: {n_icr:,})",
        f"Columns          : {master.shape[1]}",
        f"Duplicate keys   : {dups}",
        f"Unique districts : {n_tot_dists} total ({n_matched_dists} matched, {n_unmatched_dists} unmatched)",
        f"Unique states    : {master['State Name'].nunique()}",
        f"Year range       : {master['Year'].min()} - {master['Year'].max()}",
        f"Rabi 2015 note   : Values are present in master and flagged via flag_rabi_incomplete=True (excluded from Chickpea panel).",
        f"Sugarcane note   : Sugarcane climate uses the calendar year only; rainfall sensitivity is expected to be weak because of irrigation.",
        "",
        "1. NULL RATES BY COLUMN GROUP",
        "-" * 68,
    ]
    for gname, cols in groups.items():
        null_pct = float(master[cols].isna().mean().mean() * 100) if cols else 0.0
        lines.append(f"  {gname:34s}: {len(cols):3d} cols | avg null = {null_pct:5.2f}%")

    lines.extend(["", "2. MATCH STATUS COUNTS (DISTRICT-YEARS)", "-" * 68])
    lines.append(master["flag_match_status"].value_counts(dropna=False).to_string())

    lines.extend(["", "3. SEASON-MATCHED IMD vs NASA CORRELATION (MATCHED ROWS)", "-" * 68])
    m_sub = master[master["flag_has_imd"] & master["flag_has_nasa"]]
    for blk in ["kharif", "rabi", "summer", "annual"]:
        sub_b = m_sub[m_sub["Year"] < 2015] if blk == "rabi" else m_sub
        r = sub_b[f"imd_rain_total_{blk}"].corr(sub_b[f"nasa_precip_total_mm_{blk}"])
        lines.append(f"  {blk:8s}: r = {r:.4f} (n={len(sub_b):,})")

    OUT_REPORT.write_text("\n".join(lines) + "\n")

    dict_rows = []
    for c in master.columns:
        if c in KEY_COLS:
            grp, src, win = "Keys", "ICRISAT", "N/A"
        elif c.startswith("icrisat_wx_"):
            grp, src, win = "ICRISAT Weather", "ICRISAT", "Monthly/Seasonal"
        elif c.startswith("icrisat_"):
            grp, src, win = "ICRISAT Crops/Inputs", "ICRISAT", "Agricultural Year"
        elif c.startswith("imd_"):
            grp, src = "IMD Climate", "IMD"
            win = next((b for b in ["kharif", "rabi", "summer", "annual"] if b in c), "N/A")
        elif c.startswith("nasa_"):
            grp, src = "NASA Climate", "NASA POWER"
            win = next((b for b in ["kharif", "rabi", "summer", "annual"] if b in c), "N/A")
        else:
            grp, src, win = "Flags", "Pipeline", "N/A"
        dict_rows.append((c, grp, src, win, round(float(master[c].isna().mean() * 100), 2)))

    pd.DataFrame(dict_rows, columns=["column", "group", "source", "season_window", "null_pct"]).to_csv(OUT_DICT, index=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
