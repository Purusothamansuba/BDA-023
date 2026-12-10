from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from shapely.geometry import Point

BASE = Path(".")
NASA_PATH = BASE / "data/raw/NASA_POWER/nasa_power_daily.csv"
BOUNDARIES_PATH = BASE / "data/processed/district_mapping/icrisat_approved_boundaries.geojson"
OUT_DAILY = BASE / "data/processed/NASA_POWER/district_daily_nasa.parquet"

WEATHER_COLS = ["T2M", "T2M_MAX", "T2M_MIN", "ALLSKY_SFC_SW_DWN", "PRECTOTCORR"]


def build_coord_district_map(gdf: gpd.GeoDataFrame, coords_df: pd.DataFrame) -> pd.DataFrame:
    pts = [Point(xy) for xy in zip(coords_df["LONGITUDE"], coords_df["LATITUDE"])]
    pts_gdf = gpd.GeoDataFrame(
        {"coord_id": coords_df["coord_id"].to_numpy()},
        geometry=pts,
        crs="EPSG:4326",
    )

    districts = gdf.reset_index().rename(columns={"index": "dist_idx"})
    joined = gpd.sjoin(pts_gdf, districts, how="inner", predicate="intersects")

    # Fallback nearest coordinate for any polygon with zero intersecting NASA POWER points
    tree = cKDTree(np.column_stack([coords_df["LONGITUDE"].to_numpy(), coords_df["LATITUDE"].to_numpy()]))
    extra_rows = []
    matched_dists = set(joined["dist_idx"].unique())

    for _, drow in districts.iterrows():
        d_idx = drow["dist_idx"]
        if d_idx not in matched_dists and drow.geometry is not None and not drow.geometry.is_empty:
            rep = drow.geometry.representative_point()
            _, nn_i = tree.query([rep.x, rep.y], k=1)
            extra_rows.append({
                "coord_id": int(coords_df.iloc[int(nn_i)]["coord_id"]),
                "dist_idx": d_idx,
                "ICRISAT_State": drow["ICRISAT_State"],
                "ICRISAT_District": drow["ICRISAT_District"],
                "NWIC_Codes": drow["NWIC_Codes"],
                "Match_Type": drow["Match_Type"],
            })

    base_map = joined[["coord_id", "dist_idx", "ICRISAT_State", "ICRISAT_District", "NWIC_Codes", "Match_Type"]]
    if extra_rows:
        base_map = pd.concat([base_map, pd.DataFrame(extra_rows)], ignore_index=True)
    return base_map.drop_duplicates(subset=["coord_id", "dist_idx"])


def clean_weather_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["date"] = pd.to_datetime(df["DATE"], errors="coerce")
    df["LATITUDE"] = pd.to_numeric(df["LATITUDE"], errors="coerce")
    df["LONGITUDE"] = pd.to_numeric(df["LONGITUDE"], errors="coerce")
    for col in WEATHER_COLS:
        if col in df.columns:
            vals = pd.to_numeric(df[col], errors="coerce").astype("float32")
            df[col] = np.where(np.isfinite(vals) & (vals > -900.0), vals, np.nan)
    return df.dropna(subset=["date", "LATITUDE", "LONGITUDE"])


def main() -> None:
    OUT_DAILY.parent.mkdir(parents=True, exist_ok=True)
    gdf = gpd.read_file(BOUNDARIES_PATH)
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    elif gdf.crs.to_string() != "EPSG:4326":
        gdf = gdf.to_crs("EPSG:4326")

    # Read in chunks so large NASA POWER CSVs stay memory-safe
    chunks = []
    coord_frames = []

    for chunk in pd.read_csv(NASA_PATH, chunksize=500_000):
        cleaned = clean_weather_df(chunk)
        if cleaned.empty:
            continue
        coord_frames.append(cleaned[["LATITUDE", "LONGITUDE"]].drop_duplicates())
        chunks.append(cleaned)

    full_df = pd.concat(chunks, ignore_index=True)
    unique_coords = (
        pd.concat(coord_frames, ignore_index=True)
        .drop_duplicates()
        .reset_index(drop=True)
    )
    unique_coords["coord_id"] = np.arange(len(unique_coords))

    full_df = full_df.merge(unique_coords, on=["LATITUDE", "LONGITUDE"], how="inner")
    coord_map = build_coord_district_map(gdf, unique_coords)

    mapped = full_df.merge(coord_map, on="coord_id", how="inner")

    present_weather = [c for c in WEATHER_COLS if c in mapped.columns]
    agg_dict = {col: "mean" for col in present_weather}

    daily_district = (
        mapped.groupby(
            ["date", "ICRISAT_State", "ICRISAT_District", "NWIC_Codes", "Match_Type"],
            as_index=False,
        )
        .agg(agg_dict)
    )

    daily_district.to_parquet(OUT_DAILY, index=False)
    print(f"Unique NASA POWER coordinates: {len(unique_coords):,}")
    print(f"Mapped district-day rows: {len(daily_district):,} -> {OUT_DAILY}")


if __name__ == "__main__":
    main()