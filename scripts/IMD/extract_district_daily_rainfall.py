from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from shapely.geometry import Point
import xarray as xr

BASE = Path(".")
IMD_DIR = BASE / "data/raw/IMD"
BOUNDARIES_PATH = BASE / "data/processed/district_mapping/icrisat_approved_boundaries.geojson"
OUT_PATH = BASE / "data/processed/IMD/district_daily_rainfall.parquet"


def build_district_grid_index(gdf: gpd.GeoDataFrame, lats: np.ndarray, lons: np.ndarray):
    lon_grid, lat_grid = np.meshgrid(lons, lats)  # shape: (n_lat, n_lon)
    lat_flat = lat_grid.ravel()
    lon_flat = lon_grid.ravel()
    points = [Point(xy) for xy in zip(lon_flat, lat_flat)]
    pts_gdf = gpd.GeoDataFrame({"pt_idx": np.arange(len(points))}, geometry=points, crs="EPSG:4326")

    # Spatial join: find all grid points inside each district polygon
    joined = gpd.sjoin(pts_gdf, gdf.reset_index().rename(columns={"index": "dist_idx"}), how="inner", predicate="intersects")

    # Fallback nearest grid point for any polygon with 0 interior/intersecting points
    tree = cKDTree(np.column_stack([lon_flat, lat_flat]))
    district_pt_map = {}

    for dist_idx, row in gdf.reset_index().iterrows():
        sub = joined[joined["dist_idx"] == dist_idx]["pt_idx"].to_numpy()
        if len(sub) == 0 and row.geometry is not None and not row.geometry.is_empty:
            rep = row.geometry.representative_point()
            _, nn_idx = tree.query([rep.x, rep.y], k=1)
            sub = np.array([int(nn_idx)], dtype=int)
        lat_i, lon_i = np.unravel_index(sub, lat_grid.shape)
        district_pt_map[dist_idx] = (lat_i, lon_i)

    return district_pt_map


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    gdf = gpd.read_file(BOUNDARIES_PATH)
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    elif gdf.crs.to_string() != "EPSG:4326":
        gdf = gdf.to_crs("EPSG:4326")

    nc_files = sorted(IMD_DIR.glob("RF25_ind*_rfp25.nc"))
    if not nc_files:
        raise FileNotFoundError(f"No IMD NetCDF files found in {IMD_DIR}")

    with xr.open_dataset(nc_files[0]) as sample_ds:
        lats = sample_ds["LATITUDE"].to_numpy()
        lons = sample_ds["LONGITUDE"].to_numpy()

    district_pt_map = build_district_grid_index(gdf, lats, lons)
    all_chunks = []

    for nc_path in nc_files:
        with xr.open_dataset(nc_path) as ds:
            rain = ds["RAINFALL"].astype("float32").to_numpy()  # (TIME, LAT, LON)
            # Mask invalid/missing rainfall values
            rain = np.where(np.isfinite(rain) & (rain >= 0.0), rain, np.nan)
            times = pd.to_datetime(ds["TIME"].to_numpy())

            for dist_idx, row in gdf.iterrows():
                lat_i, lon_i = district_pt_map[dist_idx]
                if len(lat_i) == 0:
                    continue
                # Mean daily rainfall across grid cells in the district polygon
                vals = rain[:, lat_i, lon_i]
                with np.errstate(all="ignore"):
                    daily_mean = np.nanmean(vals, axis=1)

                all_chunks.append(
                    pd.DataFrame({
                        "date": times,
                        "ICRISAT_State": row["ICRISAT_State"],
                        "ICRISAT_District": row["ICRISAT_District"],
                        "NWIC_Codes": row["NWIC_Codes"],
                        "Match_Type": row["Match_Type"],
                        "rainfall_mm": daily_mean.astype("float32"),
                    })
                )
        print(f"Processed {nc_path.name} ({len(times)} days)")

    out_df = pd.concat(all_chunks, ignore_index=True)
    out_df.to_parquet(OUT_PATH, index=False)
    print(f"Saved {len(out_df):,} district-day rows -> {OUT_PATH}")


if __name__ == "__main__":
    main()