from pathlib import Path
import geopandas as gpd
import pandas as pd
from shapely.ops import unary_union

BASE = Path(".")
CROSSWALK_PATH = BASE / "data/processed/district_mapping/icrisat_nwic_crosswalk.csv"
BOUNDARY_PATH = BASE / "boundary_coordinates/district_nwic.GeoJSON"
OUT_GEOJSON = BASE / "data/processed/district_mapping/icrisat_resolved_boundaries.geojson"
OUT_AUDIT = BASE / "data/processed/district_mapping/crosswalk_geometry_audit.csv"


def parse_codes(raw_codes: str) -> list[str]:
    if pd.isna(raw_codes) or not str(raw_codes).strip():
        return []
    return [c.strip().lstrip("0") or "0" for c in str(raw_codes).split("|") if c.strip()]


def main():
    cw = pd.read_csv(CROSSWALK_PATH, dtype=str).fillna("")
    gdf = gpd.read_file(BOUNDARY_PATH)

    # Normalize dtcode strings (e.g., "063" and "63" both match "63")
    gdf["code_norm"] = gdf["dtcode"].astype(str).str.strip().str.lstrip("0").replace("", "0")
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")

    code_to_geoms = {
        code: list(group.geometry)
        for code, group in gdf.groupby("code_norm")
    }

    resolved_rows = []
    audit_rows = []

    for idx, row in cw.iterrows():
        codes = parse_codes(row["NWIC_Codes"])
        found_geoms = []
        missing_codes = []

        for c in codes:
            if c in code_to_geoms:
                found_geoms.extend(code_to_geoms[c])
            else:
                missing_codes.append(c)

        geom = unary_union(found_geoms) if found_geoms else None
        status = "resolved" if geom is not None and not missing_codes else (
            "partial" if geom is not None else "missing_geometry"
        )

        audit_rows.append({
            "row_idx": idx,
            "ICRISAT_State": row["ICRISAT_State"],
            "ICRISAT_District": row["ICRISAT_District"],
            "Match_Type": row["Match_Type"],
            "Match_Status": row["Match_Status"],
            "NWIC_Codes": row["NWIC_Codes"],
            "n_polygons": len(found_geoms),
            "missing_codes": ",".join(missing_codes),
            "geometry_status": status,
        })

        if geom is not None:
            resolved_rows.append({
                "ICRISAT_State": row["ICRISAT_State"],
                "ICRISAT_District": row["ICRISAT_District"],
                "NWIC_Districts": row["NWIC_Districts"],
                "NWIC_Codes": row["NWIC_Codes"],
                "Match_Type": row["Match_Type"],
                "Match_Status": row["Match_Status"],
                "geometry_status": status,
                "geometry": geom,
            })

    audit_df = pd.DataFrame(audit_rows)
    audit_df.to_csv(OUT_AUDIT, index=False)

    if resolved_rows:
        out_gdf = gpd.GeoDataFrame(resolved_rows, crs=gdf.crs)
        out_gdf.to_file(OUT_GEOJSON, driver="GeoJSON")
        print(f"Wrote {len(out_gdf)} geometries to {OUT_GEOJSON}")

    print(f"Wrote audit log to {OUT_AUDIT}")
    print(audit_df.groupby(["Match_Status", "geometry_status"]).size())


if __name__ == "__main__":
    main()