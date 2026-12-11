from pathlib import Path
from difflib import SequenceMatcher
import re
import geopandas as gpd
import pandas as pd

BASE = Path(".")
UNMATCHED_PATH = BASE / "data/processed/ICRISAT/icrisat_imd_unmatched_audit.csv"
NWIC_PATH = BASE / "boundary_coordinates/district_nwic.GeoJSON"
CROSSWALK_PATH = BASE / "data/processed/district_mapping/icrisat_nwic_crosswalk.csv"
OUT_STATUS = BASE / "data/processed/district_mapping/district_match_status.csv"

STATE_ALIASES = {
    "orissa": "odisha",
    "uttaranchal": "uttarakhand",
}

DISTRICT_ALIASES = {
    "kadapaysr": ["ysr", "cuddapah", "kadapa"],
    "northcacharhil": ["dimahasao", "northcacharhills"],
    "phulbanikandhamal": ["kandhamal", "phulbani"],
    "mayurbhanja": ["mayurbhanj"],
    "keonjhar": ["kendujhar", "keonjhar"],
    "bolangir": ["balangir", "bolangir"],
    "baleshwar": ["balasore", "baleshwar"],
    "sonepur": ["subarnapur", "sonepur"],
    "deogarh": ["debagarh", "deogarh"],
    "angul": ["anugul", "angul"],
    "jajpur": ["jajapur", "jajpur"],
    "jagatsinghpur": ["jagatsinghapur", "jagatsinghpur"],
    "kendrapara": ["kendrapara", "kendrapada"],
    "khurda": ["khordha", "khurda"],
    "nabarangpur": ["nabarangapur", "nabarangpur"],
    "boudh": ["baudh", "boudh"],
}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def main() -> None:
    unm = pd.read_csv(UNMATCHED_PATH)[["State Name", "Dist Name"]].drop_duplicates()
    nwic = gpd.read_file(NWIC_PATH)
    crosswalk = pd.read_csv(CROSSWALK_PATH)

    # Identify state & district columns in NWIC
    st_col = next(c for c in nwic.columns if "state" in c.lower() and "name" in c.lower() or c.lower() in ("state", "st_nm", "state_name"))
    dt_col = next(c for c in nwic.columns if "dist" in c.lower() and "name" in c.lower() or c.lower() in ("district", "dtname", "dist_name"))

    nwic["_st_norm"] = nwic[st_col].apply(norm)
    nwic["_dt_norm"] = nwic[dt_col].apply(norm)

    status_rows = []
    for _, r in crosswalk[["ICRISAT_State", "ICRISAT_District"]].drop_duplicates().iterrows():
        status_rows.append({
            "ICRISAT_State": r["ICRISAT_State"],
            "ICRISAT_District": r["ICRISAT_District"],
            "status": "matched",
            "reason": "existing_crosswalk",
        })

    new_polys = []
    for _, row in unm.iterrows():
        st = row["State Name"]
        dt = row["Dist Name"]
        st_n = STATE_ALIASES.get(norm(st), norm(st))
        dt_n = norm(dt)

        cand_st = nwic[nwic["_st_norm"] == st_n]
        if cand_st.empty:
            status_rows.append({
                "ICRISAT_State": st,
                "ICRISAT_District": dt,
                "status": "unmatched",
                "reason": f"state_not_in_nwic ({st})",
            })
            continue

        # 1. Exact or alias match
        aliases = [dt_n] + DISTRICT_ALIASES.get(dt_n, [])
        hit = cand_st[cand_st["_dt_norm"].isin(aliases)]
        match_reason = "alias_or_exact"

        # 2. High-confidence fuzzy match (>= 0.80) within same state
        if hit.empty:
            best_score = 0.0
            best_idx = None
            for idx, crow in cand_st.iterrows():
                score = SequenceMatcher(None, dt_n, crow["_dt_norm"]).ratio()
                if score > best_score:
                    best_score = score
                    best_idx = idx
            if best_score >= 0.80 and best_idx is not None:
                hit = cand_st.loc[[best_idx]]
                match_reason = f"fuzzy_same_state (score={best_score:.2f})"

        if not hit.empty:
            geom = hit.geometry.union_all() if hasattr(hit.geometry, "union_all") else hit.geometry.unary_union
            new_polys.append({
                "ICRISAT_State": st,
                "ICRISAT_District": dt,
                "NWIC_Codes": str(hit.index.tolist()),
                "Match_Type": match_reason,
                "geometry": geom,
            })
            status_rows.append({
                "ICRISAT_State": st,
                "ICRISAT_District": dt,
                "status": "auto-matched",
                "reason": match_reason,
            })
        else:
            status_rows.append({
                "ICRISAT_State": st,
                "ICRISAT_District": dt,
                "status": "unmatched",
                "reason": "no_high_confidence_match_in_state",
            })

    status_df = pd.DataFrame(status_rows)
    status_df.to_csv(OUT_STATUS, index=False)
    print("Match status summary:")
    print(status_df["status"].value_counts().to_string())
    print("\nRemaining unmatched by state:")
    rem = status_df[status_df["status"] == "unmatched"]
    if not rem.empty:
        print(rem.groupby("ICRISAT_State").size().sort_values(ascending=False).to_string())


if __name__ == "__main__":
    main()
