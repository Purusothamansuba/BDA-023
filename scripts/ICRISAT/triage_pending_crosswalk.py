from pathlib import Path
import pandas as pd

BASE = Path(".")
MAP_DIR = BASE / "data/processed/district_mapping"
CW_PATH = MAP_DIR / "icrisat_nwic_crosswalk.csv"
AUDIT_PATH = MAP_DIR / "crosswalk_geometry_audit.csv"
OUT_REVIEW = MAP_DIR / "pending_crosswalk_review.csv"


def main():
    cw = pd.read_csv(CW_PATH, dtype=str).fillna("")
    audit = pd.read_csv(AUDIT_PATH, dtype=str).fillna("")

    merged = cw.merge(
        audit[["ICRISAT_State", "ICRISAT_District", "n_polygons", "missing_codes", "geometry_status"]],
        on=["ICRISAT_State", "ICRISAT_District"],
        how="left",
    )

    pending = merged[merged["Match_Status"] != "approved"].copy()
    pending.to_csv(OUT_REVIEW, index=False)

    print("Pending breakdown by Match_Type and geometry_status:")
    print(
        pending.groupby(["Match_Type", "geometry_status"])
        .size()
        .reset_index(name="count")
        .to_string(index=False)
    )
    print(f"\nSaved {len(pending)} pending rows to {OUT_REVIEW}")


if __name__ == "__main__":
    main()