from datetime import datetime
from pathlib import Path
import re
import shutil
import geopandas as gpd
import pandas as pd
from shapely.ops import unary_union

BASE = Path(".")
MAP_DIR = BASE / "data/processed/district_mapping"
BACKUP_DIR = MAP_DIR / "backups"

CW_PATH = MAP_DIR / "icrisat_nwic_crosswalk.csv"
NWIC_REF_PATH = MAP_DIR / "nwic_district_reference.csv"
BOUNDARY_PATH = BASE / "boundary_coordinates/district_nwic.GeoJSON"

OUT_GEOJSON = MAP_DIR / "icrisat_resolved_boundaries.geojson"
OUT_AUDIT = MAP_DIR / "crosswalk_geometry_audit.csv"
OUT_READY = MAP_DIR / "icrisat_approved_boundaries.geojson"

# Known multi-district splits to ensure both descendant polygons are unioned when present
SPLIT_TARGETS = {
    ("westbengal", "burdwan"): ["Purba Bardhaman", "Paschim Bardhaman"],
    ("tamilnadu", "chengalpattumgrkancheepuram"): ["Kanchipuram", "Chengalpattu"],
}


def norm(val: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(val).lower())


def norm_code(code: str) -> str:
    s = str(code).strip()
    if not s:
        return ""
    return s.lstrip("0") or "0"


def parse_codes(raw_codes: str) -> list[str]:
    if not raw_codes:
        return []
    seen = []
    for part in str(raw_codes).split("|"):
        c = norm_code(part)
        if c and c not in seen:
            seen.append(c)
    return seen


def backup_existing() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    for p in [CW_PATH, OUT_GEOJSON]:
        if p.exists():
            shutil.copy2(p, BACKUP_DIR / f"{p.stem}_{ts}{p.suffix}")


def build_code_lookup(nwic_ref: pd.DataFrame, gdf: gpd.GeoDataFrame) -> dict[tuple[str, str], str]:
    lookup: dict[tuple[str, str], str] = {}

    # 1. From NWIC reference CSV
    state_col = next((c for c in ["state_name", "State Name", "state"] if c in nwic_ref.columns), None)
    dist_col = next((c for c in ["district", "Dist Name", "District"] if c in nwic_ref.columns), None)
    code_col = next((c for c in ["dtcode", "DT_CODE", "code"] if c in nwic_ref.columns), None)

    if state_col and dist_col and code_col:
        for _, r in nwic_ref.iterrows():
            s_key = norm(r[state_col])
            d_key = norm(r[dist_col])
            c_norm = norm_code(r[code_col])
            if s_key and d_key and c_norm:
                lookup[(s_key, d_key)] = c_norm

    # 2. Supplement / backfill from GeoJSON attributes
    g_state_col = next((c for c in ["state_name", "State Name", "state"] if c in gdf.columns), None)
    g_dist_col = next((c for c in ["district", "Dist Name", "District"] if c in gdf.columns), None)
    g_code_col = next((c for c in ["dtcode", "DT_CODE", "code"] if c in gdf.columns), None)

    if g_state_col and g_dist_col and g_code_col:
        for _, r in gdf.iterrows():
            s_key = norm(r[g_state_col])
            d_key = norm(r[g_dist_col])
            c_norm = norm_code(r[g_code_col])
            if s_key and d_key and c_norm and (s_key, d_key) not in lookup:
                lookup[(s_key, d_key)] = c_norm

    return lookup


def main() -> None:
    backup_existing()

    cw = pd.read_csv(CW_PATH, dtype=str).fillna("")
    nwic_ref = pd.read_csv(NWIC_REF_PATH, dtype=str).fillna("") if NWIC_REF_PATH.exists() else pd.DataFrame()
    gdf = gpd.read_file(BOUNDARY_PATH)

    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")

    g_code_col = next((c for c in ["dtcode", "DT_CODE", "code"] if c in gdf.columns), "dtcode")
    gdf["code_norm"] = gdf[g_code_col].apply(norm_code)

    code_to_geoms: dict[str, list] = {
        code: list(group.geometry)
        for code, group in gdf.groupby("code_norm")
        if code
    }
    lookup = build_code_lookup(nwic_ref, gdf)

    resolved_rows = []
    audit_rows = []

    for idx, row in cw.iterrows():
        state = row["ICRISAT_State"].strip()
        dist = row["ICRISAT_District"].strip()
        match_type = row["Match_Type"].strip().lower()
        status = row["Match_Status"].strip().lower()
        remarks = row["Remarks"].strip()

        s_key, d_key = norm(state), norm(dist)
        nwic_dists = [d.strip() for d in row["NWIC_Districts"].split("|") if d.strip()]
        codes = parse_codes(row["NWIC_Codes"])

        # Ensure split districts include known descendant targets when available
        if (s_key, d_key) in SPLIT_TARGETS:
            for target_name in SPLIT_TARGETS[(s_key, d_key)]:
                if target_name not in nwic_dists:
                    nwic_dists.append(target_name)
                t_code = lookup.get((s_key, norm(target_name)), "")
                if t_code and t_code not in codes:
                    codes.append(t_code)

        # Backfill missing code for single-target rows if lookup has it
        if not codes and nwic_dists:
            for nd in nwic_dists:
                found = lookup.get((s_key, norm(nd)), "")
                if found and found not in codes:
                    codes.append(found)

        found_geoms = []
        missing_codes = []
        for c in codes:
            if c in code_to_geoms:
                found_geoms.extend(code_to_geoms[c])
            else:
                missing_codes.append(c)

        geom = unary_union(found_geoms) if found_geoms else None
        if geom is not None and not missing_codes:
            geom_status = "resolved"
        elif geom is not None:
            geom_status = "partial"
        else:
            geom_status = "missing_geometry"

        # Finalize Match_Status for safe categories while leaving split/uncertain for review
        if match_type == "exact":
            status = "approved"
        elif match_type in {"spelling", "renamed"}:
            if geom_status == "resolved":
                status = "approved"
                if "auto-approved" not in remarks.lower():
                    remarks = f"{remarks}; auto-approved after geometry verification".lstrip("; ")
            else:
                status = "pending"
                if "missing geometry" not in remarks.lower():
                    remarks = f"{remarks}; needs NWIC_Codes fix before approval".lstrip("; ")
        elif match_type == "split":
            status = "pending"
        else:
            status = "pending"

        cw.at[idx, "ICRISAT_State"] = state
        cw.at[idx, "ICRISAT_District"] = dist
        cw.at[idx, "NWIC_Districts"] = " | ".join(nwic_dists)
        cw.at[idx, "NWIC_Codes"] = " | ".join(codes)
        cw.at[idx, "Match_Status"] = status
        cw.at[idx, "Remarks"] = remarks

        audit_rows.append({
            "row_idx": idx,
            "ICRISAT_State": state,
            "ICRISAT_District": dist,
            "Match_Type": match_type,
            "Match_Status": status,
            "NWIC_Codes": " | ".join(codes),
            "n_polygons": len(found_geoms),
            "missing_codes": ",".join(missing_codes),
            "geometry_status": geom_status,
        })

        if geom is not None:
            resolved_rows.append({
                "ICRISAT_State": state,
                "ICRISAT_District": dist,
                "NWIC_Districts": " | ".join(nwic_dists),
                "NWIC_Codes": " | ".join(codes),
                "Match_Type": match_type,
                "Match_Status": status,
                "geometry_status": geom_status,
                "geometry": geom,
            })

    cw.to_csv(CW_PATH, index=False)
    audit_df = pd.DataFrame(audit_rows)
    audit_df.to_csv(OUT_AUDIT, index=False)

    if resolved_rows:
        out_gdf = gpd.GeoDataFrame(resolved_rows, crs=gdf.crs)
        out_gdf.to_file(OUT_GEOJSON, driver="GeoJSON")

        approved_gdf = out_gdf[out_gdf["Match_Status"] == "approved"]
        approved_gdf.to_file(OUT_READY, driver="GeoJSON")
        print(f"Saved {len(out_gdf)} total resolved geometries -> {OUT_GEOJSON}")
        print(f"Saved {len(approved_gdf)} approved geometries -> {OUT_READY}")

    print("\nFinal Crosswalk Counts:")
    print(cw.groupby(["Match_Type", "Match_Status"]).size())
    print("\nFinal Geometry Audit Counts:")
    print(audit_df.groupby(["Match_Status", "geometry_status"]).size())


if __name__ == "__main__":
    main()