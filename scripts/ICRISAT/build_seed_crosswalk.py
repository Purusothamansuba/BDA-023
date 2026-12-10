from pathlib import Path
import re
import pandas as pd

BASE = Path(".")
MAP_DIR = BASE / "data/processed/district_mapping"

EXACT_PATH = MAP_DIR / "exact_matches.csv"
UNMATCHED_PATH = MAP_DIR / "unmatched_icrisat_districts.csv"
CANDIDATES_PATH = MAP_DIR / "unmatched_candidates.csv"
NWIC_REF_PATH = MAP_DIR / "nwic_district_reference.csv"
OUT_PATH = MAP_DIR / "icrisat_nwic_crosswalk.csv"


def norm(val: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(val).lower())


# Known historical renames and multi-district splits (verify codes against nwic_district_reference.csv)
KNOWN_RENAMES = {
    ("uttarpradesh", "allahabad"): ["Prayagraj"],
    ("uttarpradesh", "faizabad"): ["Ayodhya"],
    ("karnataka", "gulbarga"): ["Kalaburagi"],
    ("madhyapradesh", "hoshangabad"): ["Narmadapuram"],
    ("assam", "northcacharhills"): ["Dima Hasao"],
    ("tamilnadu", "chidambanartoothukudi"): ["Thoothukudi"],
}

KNOWN_SPLITS = {
    ("westbengal", "burdwan"): ["Purba Bardhaman", "Paschim Bardhaman"],
    ("tamilnadu", "chengalpattumgrkancheepuram"): ["Kanchipuram", "Chengalpattu"],
    ("tamilnadu", "northarcotvellore"): ["Vellore"],  # expand with all descendant NWIC names if needed
    ("tamilnadu", "southarcotcuddalore"): ["Cuddalore"],
    ("karnataka", "bangalorerural"): ["Bengaluru Rural"],
    ("karnataka", "bangaloreurban"): ["Bengaluru Urban"],
}


def main():
    exact = pd.read_csv(EXACT_PATH)
    unmatched = pd.read_csv(UNMATCHED_PATH)
    candidates = pd.read_csv(CANDIDATES_PATH)
    nwic_ref = pd.read_csv(NWIC_REF_PATH)

    # Build lookup: (state_norm, district_norm) -> dtcode
    code_lookup = {}
    for _, r in nwic_ref.iterrows():
        s_key = norm(r.get("state_name", r.get("State Name", "")))
        d_key = norm(r.get("district", r.get("Dist Name", "")))
        code_lookup[(s_key, d_key)] = str(r.get("dtcode", ""))

    rows = []

    # 1. Exact matches
    for _, r in exact.iterrows():
        state = r["ICRISAT_State"] if "ICRISAT_State" in r else r["State Name"]
        dist = r["ICRISAT_District"] if "ICRISAT_District" in r else r["Dist Name"]
        s_key, d_key = norm(state), norm(dist)
        code = code_lookup.get((s_key, d_key), "")
        rows.append({
            "ICRISAT_State": state,
            "ICRISAT_District": dist,
            "NWIC_Districts": dist,
            "NWIC_Codes": code,
            "Match_Type": "exact",
            "Match_Status": "approved",
            "Remarks": "Normalized exact state + district match",
        })

    # 2. Unmatched districts
    for _, r in unmatched.iterrows():
        state = r["ICRISAT_State"] if "ICRISAT_State" in r else r["State Name"]
        dist = r["ICRISAT_District"] if "ICRISAT_District" in r else r["Dist Name"]
        s_key, d_key = norm(state), norm(dist)

        sub = candidates[
            (candidates["ICRISAT_State"] == state)
            & (candidates["ICRISAT_District"] == dist)
        ].sort_values("Similarity", ascending=False)

        top = sub.iloc[0] if not sub.empty else None
        top_score = float(top["Similarity"]) if top is not None else 0.0

        if (s_key, d_key) in KNOWN_SPLITS:
            targets = KNOWN_SPLITS[(s_key, d_key)]
            codes = [code_lookup.get((s_key, norm(t)), "") for t in targets]
            rows.append({
                "ICRISAT_State": state,
                "ICRISAT_District": dist,
                "NWIC_Districts": " | ".join(targets),
                "NWIC_Codes": " | ".join(codes),
                "Match_Type": "split",
                "Match_Status": "pending",
                "Remarks": "Historical split/reorganization; verify descendant polygons before union",
            })
        elif (s_key, d_key) in KNOWN_RENAMES:
            targets = KNOWN_RENAMES[(s_key, d_key)]
            codes = [code_lookup.get((s_key, norm(t)), "") for t in targets]
            rows.append({
                "ICRISAT_State": state,
                "ICRISAT_District": dist,
                "NWIC_Districts": " | ".join(targets),
                "NWIC_Codes": " | ".join(codes),
                "Match_Type": "renamed",
                "Match_Status": "pending",
                "Remarks": "Known district rename; confirm boundary continuity",
            })
        elif top is not None and top_score >= 80.0:
            rows.append({
                "ICRISAT_State": state,
                "ICRISAT_District": dist,
                "NWIC_Districts": top["Candidate_District"],
                "NWIC_Codes": str(top["Candidate_Code"]),
                "Match_Type": "spelling",
                "Match_Status": "pending",
                "Remarks": f"High fuzzy score ({top_score:.1f}%); verify spelling variant",
            })
        else:
            cand_dist = top["Candidate_District"] if top is not None else ""
            cand_code = str(top["Candidate_Code"]) if top is not None else ""
            rows.append({
                "ICRISAT_State": state,
                "ICRISAT_District": dist,
                "NWIC_Districts": cand_dist,
                "NWIC_Codes": cand_code,
                "Match_Type": "uncertain",
                "Match_Status": "pending",
                "Remarks": f"Top fuzzy score {top_score:.1f}%; manual boundary/name audit required",
            })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT_PATH, index=False)
    print(f"Wrote {len(out_df)} rows to {OUT_PATH}")
    print(out_df.groupby(["Match_Type", "Match_Status"]).size())


if __name__ == "__main__":
    main()