from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0, str(Path("config").resolve()))
from season_config import CROP_SEASONS, MIN_CROP_YEARS, MIN_CROP_AREA_1000_HA

BASE = Path(".")
IN_MASTER = BASE / "combined dataset/data/icrisat_imd_nasa_master_v1.parquet"
OUT_PARQUET = BASE / "combined dataset/data/icrisat_crop_season_final_v1.parquet"
OUT_DICT = BASE / "combined dataset/text/v1_data_dictionary.csv"
OUT_SUMMARY = BASE / "combined dataset/text/v1_summary_report.txt"
OUT_LEGACY_SUMMARY = BASE / "combined dataset/text/dataset_summary.txt"

CROPS = ["RICE", "PEARL MILLET", "GROUNDNUT", "CHICKPEA", "SUGARCANE"]


def main() -> None:
    OUT_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    OUT_DICT.parent.mkdir(parents=True, exist_ok=True)

    master = pd.read_parquet(IN_MASTER)
    matched = master[master["flag_has_imd"] & master["flag_has_nasa"]].copy()

    crop_frames = []
    audit_lines = [
        "ICRISAT + IMD + NASA POWER: CROP PANEL (v1, DERIVED FROM MASTER)",
        "=" * 68,
        f"Source Master  : {IN_MASTER}",
        f"Output Parquet : {OUT_PARQUET}",
        f"Master rows    : {len(master):,} | Matched rows (has_imd & has_nasa): {len(matched):,}",
        f"Coverage rule  : MIN_CROP_YEARS = {MIN_CROP_YEARS}, MIN_CROP_AREA_1000_HA = {MIN_CROP_AREA_1000_HA}",
        "",
        "1. FILTERING & DROPPED COUNTS PER CROP",
        "-" * 68,
    ]

    for crop in CROPS:
        blk = CROP_SEASONS[crop]["season"].lower()
        y_col = f"icrisat_{crop} YIELD (Kg per ha)"
        a_col = f"icrisat_{crop} AREA (1000 ha)"

        sub = matched.copy()
        if blk == "rabi":
            sub = sub[~sub["flag_rabi_incomplete"]].copy()

        n_total = len(sub)
        n_null = int((sub[y_col].isna() | sub[a_col].isna()).sum())
        n_zero_or_neg = int((~(sub[y_col].isna() | sub[a_col].isna()) & ((sub[y_col] <= 0) | (sub[a_col] < MIN_CROP_AREA_1000_HA))).sum())

        valid = sub[(sub[y_col] > 0) & (sub[a_col] >= MIN_CROP_AREA_1000_HA)].copy()
        n_pos = len(valid)

        valid["crop_valid_years"] = valid.groupby(["State Code", "Dist Code"])["Year"].transform("nunique")
        kept = valid[valid["crop_valid_years"] >= MIN_CROP_YEARS].copy()
        n_dropped_cov = n_pos - len(kept)
        n_dists_before = valid[["State Code", "Dist Code"]].drop_duplicates().shape[0]
        n_dists_after = kept[["State Code", "Dist Code"]].drop_duplicates().shape[0]

        audit_lines.append(
            f"  {crop:13s} ({blk:6s}): raw={n_total:5,d} | null={n_null:4,d} | zero/neg={n_zero_or_neg:5,d} | "
            f"pos={n_pos:5,d} | dropped_cov(<{MIN_CROP_YEARS}y)={n_dropped_cov:4,d} | "
            f"kept={len(kept):5,d} rows ({n_dists_after}/{n_dists_before} districts)"
        )

        out = pd.DataFrame({
            "State Code": kept["State Code"].astype(int),
            "Dist Code": kept["Dist Code"].astype(int),
            "State Name": kept["State Name"].astype(str),
            "Dist Name": kept["Dist Name"].astype(str),
            "Crop": crop,
            "Season": blk.upper(),
            "Agricultural Year": kept["Year"].astype(int),
            "Yield (Kg per ha)": kept[y_col].astype(float),
            "Area (1000 ha)": kept[a_col].astype(float),
            "imd_total_rainfall_mm": kept[f"imd_rain_total_{blk}"].astype(float),
            "imd_mean_daily_rainfall_mm": kept[f"imd_rain_mean_daily_{blk}"].astype(float),
            "imd_max_daily_rainfall_mm": kept[f"imd_rain_max_daily_{blk}"].astype(float),
            "imd_rain_days_2_5mm": kept[f"imd_rain_days_2_5mm_{blk}"].astype(int),
            "nasa_t2m_mean": kept[f"nasa_t2m_mean_{blk}"].astype(float),
            "nasa_t2m_max_mean": kept[f"nasa_t2m_max_mean_{blk}"].astype(float),
            "nasa_t2m_max_abs": kept[f"nasa_t2m_max_abs_{blk}"].astype(float),
            "nasa_t2m_min_mean": kept[f"nasa_t2m_min_mean_{blk}"].astype(float),
            "nasa_t2m_min_abs": kept[f"nasa_t2m_min_abs_{blk}"].astype(float),
            "nasa_solar_mean": kept[f"nasa_solar_mean_{blk}"].astype(float),
            "nasa_hot_days_35c": kept[f"nasa_hot_days_35c_{blk}"].astype(int),
            "nasa_diurnal_range_mean": kept[f"nasa_diurnal_range_mean_{blk}"].astype(float),
            "nasa_precip_total_mm": kept[f"nasa_precip_total_mm_{blk}"].astype(float),
            "imd_total_rainfall_mm_clim_mean": kept[f"imd_rain_total_{blk}_clim_mean"].astype(float),
            "imd_total_rainfall_mm_anom_abs": kept[f"imd_rain_total_{blk}_anom_abs"].astype(float),
            "imd_total_rainfall_mm_anom_z": kept[f"imd_rain_total_{blk}_anom_z"].astype(float),
            "nasa_t2m_mean_clim_mean": kept[f"nasa_t2m_mean_{blk}_clim_mean"].astype(float),
            "nasa_t2m_mean_anom_abs": kept[f"nasa_t2m_mean_{blk}_anom_abs"].astype(float),
            "nasa_t2m_mean_anom_z": kept[f"nasa_t2m_mean_{blk}_anom_z"].astype(float),
            "has_IMD": kept["flag_has_imd"].astype(bool),
            "has_NASA": kept["flag_has_nasa"].astype(bool),
            "crop_valid_years": kept["crop_valid_years"].astype(int),
        })
        crop_frames.append(out)

    v1 = pd.concat(crop_frames, ignore_index=True)
    dups = v1.duplicated(subset=["State Code", "Dist Code", "Crop", "Agricultural Year"]).sum()
    assert dups == 0, f"Found {dups} duplicate keys!"

    v1.to_parquet(OUT_PARQUET, index=False)

    audit_lines.extend([
        "",
        "2. FINAL CROP PANEL PROFILE",
        "-" * 68,
        f"  Total rows       : {len(v1):,}",
        f"  Total columns    : {v1.shape[1]}",
        f"  Unique districts : {v1[['State Code', 'Dist Code']].drop_duplicates().shape[0]}",
        f"  Unique states    : {v1['State Name'].nunique()}",
        f"  Year range       : {v1['Agricultural Year'].min()} - {v1['Agricultural Year'].max()}",
        f"  Duplicate keys   : {dups}",
        "",
        "3. CLIMATE RANGES & NULL CHECKS PER CROP",
        "-" * 68,
    ])
    for crop, g in v1.groupby("Crop"):
        audit_lines.append(
            f"  {crop:13s} | rows={len(g):5,d} | dists={g[['State Code','Dist Code']].drop_duplicates().shape[0]:3d} | "
            f"yrs_per_dist=[{g['crop_valid_years'].min()}..{g['crop_valid_years'].max()}] | "
            f"imd_rain=[{g['imd_total_rainfall_mm'].min():.1f}, {g['imd_total_rainfall_mm'].max():.1f}] mm | "
            f"t2m_mean=[{g['nasa_t2m_mean'].min():.1f}, {g['nasa_t2m_mean'].max():.1f}] C | "
            f"nulls={int(g.isna().sum().sum())}"
        )

    OUT_SUMMARY.write_text("\n".join(audit_lines) + "\n")
    OUT_LEGACY_SUMMARY.write_text("\n".join(audit_lines) + "\n")
    print("\n".join(audit_lines))


if __name__ == "__main__":
    main()
