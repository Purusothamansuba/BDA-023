import os
import re
import pandas as pd
import geopandas as gpd

# Paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

ICRISAT_PATH = os.path.join(
    BASE_DIR,
    "data/processed/ICRISAT/district_lookup"
)

BOUNDARY_PATH = os.path.join(
    BASE_DIR,
    "boundary_coordinates/district_nwic.GeoJSON"
)

OUTPUT_DIR = os.path.join(
    BASE_DIR,
    "data/processed/district_mapping"
)

os.makedirs(OUTPUT_DIR, exist_ok=True)


def normalize_name(value):
    if pd.isna(value):
        return ""

    value = str(value).lower().strip()
    value = re.sub(r"[^a-z0-9]", "", value)

    return value


# Load ICRISAT district lookup
icrisat = pd.read_parquet(ICRISAT_PATH)

# Load district boundaries
boundaries = gpd.read_file(BOUNDARY_PATH)

print("ICRISAT districts:", len(icrisat))
print("NWIC polygons:", len(boundaries))


# Normalize names
icrisat["state_key"] = icrisat["State Name"].apply(normalize_name)
icrisat["district_key"] = icrisat["Dist Name"].apply(normalize_name)

boundaries["state_key"] = boundaries["state_name"].apply(normalize_name)
boundaries["district_key"] = boundaries["district"].apply(normalize_name)


# Match using state + district names
merged = icrisat.merge(
    boundaries[
        [
            "state_name",
            "district",
            "dtcode",
            "geometry",
            "state_key",
            "district_key"
        ]
    ],
    on=["state_key", "district_key"],
    how="left",
    indicator=True
)


# Separate matched and unmatched records
matched = merged[merged["_merge"] == "both"].copy()
unmatched = merged[merged["_merge"] == "left_only"].copy()

print("\nExact matches:", len(matched))
print("Unmatched ICRISAT districts:", len(unmatched))


# Export audit files
matched.drop(columns=["state_key", "district_key", "_merge"]).to_csv(
    os.path.join(OUTPUT_DIR, "exact_matches.csv"),
    index=False
)

unmatched.drop(
    columns=["state_key", "district_key", "_merge",
             "state_name", "district", "dtcode", "geometry"],
    errors="ignore"
).to_csv(
    os.path.join(OUTPUT_DIR, "unmatched_icrisat_districts.csv"),
    index=False
)

boundaries[
    ["state_name", "district", "dtcode"]
].drop_duplicates().to_csv(
    os.path.join(OUTPUT_DIR, "nwic_district_reference.csv"),
    index=False
)

print("\nFiles saved to:", OUTPUT_DIR)
print("\nUnmatched districts:")
print(unmatched[["State Name", "Dist Name"]].to_string(index=False))