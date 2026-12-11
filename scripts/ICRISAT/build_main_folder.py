from datetime import datetime
import hashlib
from pathlib import Path
import shutil
import geopandas as gpd
import numpy as np
import pandas as pd

BASE = Path(".")
MAIN = BASE / "main"

SUBDIRS = [
    "config",
    "data/master",
    "data/crop_panel",
    "data/features",
    "geography",
    "clustering/results",
    "clustering/k_selection",
    "clustering/scripts",
    "docs/dictionaries",
    "docs/reports",
    "docs/figures",
    "app",
]

CROPS = ["rice", "chickpea", "groundnut", "pearl_millet", "sugarcane"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_and_verify(src: Path, dst: Path) -> None:
    assert src.exists(), f"Missing source: {src}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    assert src.stat().st_size == dst.stat().st_size, f"Size mismatch: {src} -> {dst}"
    assert sha256(src) == sha256(dst), f"Checksum mismatch: {src} -> {dst}"


def get_shape(path: Path) -> tuple[str, str]:
    suf = path.suffix.lower()
    if suf == ".parquet":
        df = pd.read_parquet(path)
        return str(len(df)), str(df.shape[1])
    if suf == ".csv":
        df = pd.read_csv(path)
        return str(len(df)), str(df.shape[1])
    return "", ""


def main() -> None:
    for d in SUBDIRS:
        (MAIN / d).mkdir(parents=True, exist_ok=True)

    copy_map: list[tuple[Path, Path]] = [
        (BASE / "config/season_config.py", MAIN / "config/season_config.py"),
        (BASE / "combined dataset/data/icrisat_imd_nasa_master_v1.parquet", MAIN / "data/master/icrisat_imd_nasa_master_v1.parquet"),
        (BASE / "combined dataset/data/icrisat_crop_season_final_v1.parquet", MAIN / "data/crop_panel/icrisat_crop_season_final_v1.parquet"),
        (BASE / "combined dataset/data/icrisat_district_crop_features_v1.parquet", MAIN / "data/features/icrisat_district_crop_features_v1.parquet"),
        (BASE / "boundary_coordinates/district_nwic.GeoJSON", MAIN / "geography/district_nwic.GeoJSON"),
        (BASE / "data/processed/district_mapping/icrisat_nwic_crosswalk.csv", MAIN / "geography/icrisat_nwic_crosswalk.csv"),
        (BASE / "data/processed/district_mapping/district_match_status.csv", MAIN / "geography/district_match_status.csv"),
        (BASE / "combined dataset/clustering/all_crops_kmeans_metrics.csv", MAIN / "clustering/k_selection/all_crops_kmeans_metrics.csv"),
        (BASE / "scripts/ICRISAT/build_district_crop_features.py", MAIN / "clustering/scripts/build_district_crop_features.py"),
        (BASE / "scripts/ICRISAT/run_kmeans_clustering.py", MAIN / "clustering/scripts/run_kmeans_clustering.py"),
        (BASE / "scripts/ICRISAT/run_final_clustering.py", MAIN / "clustering/scripts/run_final_clustering.py"),
        (BASE / "combined dataset/text/master_v1_data_dictionary.csv", MAIN / "docs/dictionaries/master_v1_data_dictionary.csv"),
        (BASE / "combined dataset/text/v1_data_dictionary.csv", MAIN / "docs/dictionaries/v1_data_dictionary.csv"),
        (BASE / "combined dataset/text/v1_features_data_dictionary.csv", MAIN / "docs/dictionaries/v1_features_data_dictionary.csv"),
        (BASE / "combined dataset/text/master_v1_build_report.txt", MAIN / "docs/reports/master_v1_build_report.txt"),
        (BASE / "combined dataset/text/v1_summary_report.txt", MAIN / "docs/reports/v1_summary_report.txt"),
        (BASE / "combined dataset/visualization/mean_crop_yields.png", MAIN / "docs/figures/mean_crop_yields.png"),
        (BASE / "combined dataset/visualization/records_by_year.png", MAIN / "docs/figures/records_by_year.png"),
        (BASE / "combined dataset/visualization/imd_seasonal_rainfall_boxplot.png", MAIN / "docs/figures/imd_seasonal_rainfall_boxplot.png"),
        (BASE / "visualization/ICRISAT_dataset_visualization/districts_per_state.png", MAIN / "docs/figures/districts_per_state.png"),
        (BASE / "visualization/ICRISAT_dataset_visualization/missing_values.png", MAIN / "docs/figures/missing_values.png"),
    ]

    for slug in CROPS:
        copy_map.append((BASE / f"combined dataset/clustering/final_{slug}_profiles.csv", MAIN / f"clustering/results/final_{slug}_profiles.csv"))
        copy_map.append((BASE / f"combined dataset/clustering/final_{slug}_labelled_districts.csv", MAIN / f"clustering/results/final_{slug}_labelled_districts.csv"))
        copy_map.append((BASE / f"combined dataset/clustering/{slug}_metrics.csv", MAIN / f"clustering/k_selection/{slug}_metrics.csv"))
        copy_map.append((BASE / f"combined dataset/visualization/clustering_{slug}_metrics.png", MAIN / f"clustering/k_selection/clustering_{slug}_metrics.png"))

    viz_dir = BASE / "visualization/ICRISAT_dataset_visualization"
    for p in sorted(viz_dir.glob("yield_*.png")):
        copy_map.append((p, MAIN / "docs/figures" / p.name))

    for src, dst in copy_map:
        copy_and_verify(src, dst)

    # 2 & 3. Verify row counts & cluster IDs
    master = pd.read_parquet(MAIN / "data/master/icrisat_imd_nasa_master_v1.parquet")
    panel = pd.read_parquet(MAIN / "data/crop_panel/icrisat_crop_season_final_v1.parquet")
    feat = pd.read_parquet(MAIN / "data/features/icrisat_district_crop_features_v1.parquet")
    status = pd.read_csv(MAIN / "geography/district_match_status.csv")

    assert len(master) == 11372, f"Master rows: {len(master)}"
    assert len(panel) == 30541, f"Panel rows: {len(panel)}"
    assert len(feat) == 1231, f"Feature rows: {len(feat)}"
    assert (status["status"] == "unmatched").sum() == 67, "Expected 67 unmatched"

    expected_counts = {"rice": 347, "chickpea": 251, "groundnut": 209, "pearl_millet": 165, "sugarcane": 259}
    for slug, exp_n in expected_counts.items():
        ldf = pd.read_csv(MAIN / f"clustering/results/final_{slug}_labelled_districts.csv")
        pdf = pd.read_csv(MAIN / f"clustering/results/final_{slug}_profiles.csv")
        assert len(ldf) == exp_n, f"{slug} rows {len(ldf)} != {exp_n}"
        for req in ["State Code", "Dist Code", "Dist Name", "State Name", "cluster", "cluster_name"]:
            assert req in ldf.columns, f"{slug} missing {req}"
        assert set(ldf["cluster"].unique()) == set(pdf["cluster"].unique()), f"{slug} cluster IDs mismatch"

    # 4. Build geography/district_boundaries_map.geojson
    matched_keys = master[master["flag_match_status"] == "matched"][["State Code", "Dist Code", "State Name", "Dist Name"]].drop_duplicates()
    cw = pd.read_csv(MAIN / "geography/icrisat_nwic_crosswalk.csv")
    nwic = gpd.read_file(MAIN / "geography/district_nwic.GeoJSON")

    # Join crosswalk to NWIC on NWIC_District_Name / NWIC_State_Name or similar
    nwic_st_col = next(c for c in nwic.columns if "state" in c.lower() and "name" in c.lower() or c.lower() in ("state", "st_nm", "state_name"))
    nwic_dt_col = next(c for c in nwic.columns if "dist" in c.lower() and "name" in c.lower() or c.lower() in ("district", "dtname", "dist_name"))
    cw_st_col = next((c for c in cw.columns if "nwic" in c.lower() and "state" in c.lower()), None)
    cw_dt_col = next((c for c in cw.columns if "nwic" in c.lower() and "dist" in c.lower()), None)

    nwic["_st"] = nwic[nwic_st_col].astype(str).str.strip().str.lower()
    nwic["_dt"] = nwic[nwic_dt_col].astype(str).str.strip().str.lower()

    matched_keys["_st"] = matched_keys["State Name"].astype(str).str.strip().str.lower()
    matched_keys["_dt"] = matched_keys["Dist Name"].astype(str).str.strip().str.lower()
    map_gdf = matched_keys.merge(nwic[["_st", "_dt", "geometry"]], on=["_st", "_dt"], how="left")
    map_gdf = map_gdf.drop(columns=["_st", "_dt"])
    missing_poly = int(map_gdf["geometry"].isna().sum())
    map_gdf = gpd.GeoDataFrame(map_gdf.dropna(subset=["geometry"]), geometry="geometry", crs=nwic.crs)
    map_gdf["geometry"] = map_gdf["geometry"].simplify(0.01, preserve_topology=True)
    map_out = MAIN / "geography/district_boundaries_map.geojson"
    map_gdf.to_file(map_out, driver="GeoJSON")
    print(f"Map GeoJSON: {len(map_gdf)} districts, missing_poly={missing_poly}, size={map_out.stat().st_size / (1024*1024):.2f} MB")

    # 5. Create docs/reports/imd_vs_nasa_agreement.csv
    m_sub = master[master["flag_has_imd"] & master["flag_has_nasa"]].copy()
    agr_rows = []
    for blk in ["kharif", "rabi", "summer"]:
        sub_b = m_sub[m_sub["Year"] < 2015] if blk == "rabi" else m_sub
        imd_c = sub_b[f"imd_rain_total_{blk}"]
        nasa_c = sub_b[f"nasa_precip_total_mm_{blk}"]
        diff = nasa_c - imd_c
        agr_rows.append({
            "season": blk,
            "n_obs": len(sub_b),
            "pearson_r": round(float(imd_c.corr(nasa_c)), 4),
            "mean_bias_nasa_minus_imd_mm": round(float(diff.mean()), 2),
            "mae_mm": round(float(diff.abs().mean()), 2),
        })
    pd.DataFrame(agr_rows).to_csv(MAIN / "docs/reports/imd_vs_nasa_agreement.csv", index=False)

    # 6. Create docs/reports/limitations.md
    lim_text = """# Known Limitations (v1)

1. **Unmatched Districts (67 of 447)**: 67 ICRISAT districts (including 30 in Odisha) could not be matched to NWIC boundary polygons and were excluded from climate extraction and clustering.
2. **Sugarcane Climate Window & Irrigation**: Sugarcane climate uses the calendar year (Jan–Dec) only; rainfall sensitivity is expected to be weak because sugarcane is heavily irrigated and spans 12–18 months.
3. **Linear Detrending Only**: Yield trends are removed using a linear fit per district-crop; non-linear structural shifts (e.g., rapid chickpea expansion) may leave residual trend in the detrended CV.
4. **Unapportioned District Boundaries**: Historical district splits and boundary changes are mapped to static NWIC polygons without area-weighted re-apportionment.
5. **Chickpea Cluster Separation**: Chickpea clusters differ mostly by yield level and volatility rather than rainfall sensitivity.
6. **Moderate Cluster Separation**: Silhouette scores of 0.26 to 0.43 across Rice, Chickpea, Groundnut, and Pearl Millet indicate moderate structure along a continuum rather than sharply separated groups (Sugarcane `k=2` is higher at 0.59).
"""
    (MAIN / "docs/reports/limitations.md").write_text(lim_text)

    # 7. Write README.md and MANIFEST.csv
    readme_text = """# BDA-023: Yield Stability Segmentation (`main`)

Self-contained snapshot of the frozen v1 datasets, clustering results, geography, and documentation.

- `config/`: Unified season and clustering configuration (`season_config.py`).
- `data/master/`: Master district-year table (`icrisat_imd_nasa_master_v1.parquet`, 11,372 rows).
- `data/crop_panel/`: Crop-season aligned panel (`icrisat_crop_season_final_v1.parquet`, 30,541 rows).
- `data/features/`: District-crop stability & sensitivity features (`icrisat_district_crop_features_v1.parquet`, 1,231 rows).
- `geography/`: NWIC boundaries, crosswalk, match status, and simplified map GeoJSON.
- `clustering/`: Final best-of-10 cluster profiles, labelled districts, k-selection metrics/plots, and reference scripts.
- `docs/`: Data dictionaries, build/limitation reports, and exploratory figures.
- `app/`: Reserved for the Streamlit application.
"""
    (MAIN / "README.md").write_text(readme_text)

    copy_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    manifest_rows = []
    total_bytes = 0
    large_files = []
    for p in sorted(MAIN.rglob("*")):
        if p.is_file() and p.name != "MANIFEST.csv":
            sz = p.stat().st_size
            total_bytes += sz
            sz_mb = round(sz / (1024 * 1024), 3)
            if sz_mb > 50.0:
                large_files.append((str(p.relative_to(MAIN)), sz_mb))
            rows, cols = get_shape(p)
            src_match = next((str(s) for s, d in copy_map if d == p), "generated")
            manifest_rows.append({
                "file": str(p.relative_to(MAIN)),
                "source_path": src_match,
                "rows": rows,
                "columns": cols,
                "size_mb": sz_mb,
                "copy_date": copy_date,
            })

    pd.DataFrame(manifest_rows).to_csv(MAIN / "MANIFEST.csv", index=False)
    print(f"MANIFEST.csv written: {len(manifest_rows)} files, total size = {total_bytes / (1024*1024):.2f} MB")
    print(f"Files > 50 MB: {large_files}")


if __name__ == "__main__":
    main()
