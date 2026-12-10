import pandas as pd
import geopandas as gpd
import re

from rapidfuzz import process, fuzz

BASE = "."

ICRISAT_PATH = (
    "data/processed/ICRISAT/district_lookup"
)

BOUNDARY_PATH = (
    "boundary_coordinates/district_nwic.GeoJSON"
)

OUTPUT = (
    "data/processed/district_mapping/"
    "unmatched_candidates.csv"
)


def normalize(value):
    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


icrisat = pd.read_parquet(ICRISAT_PATH)

boundaries = gpd.read_file(BOUNDARY_PATH)

icrisat["state_key"] = (
    icrisat["State Name"].apply(normalize)
)

icrisat["district_key"] = (
    icrisat["Dist Name"].apply(normalize)
)

boundaries["state_key"] = (
    boundaries["state_name"].apply(normalize)
)

boundaries["district_key"] = (
    boundaries["district"].apply(normalize)
)

# Identify exact matches
exact = icrisat.merge(
    boundaries[
        ["state_key", "district_key"]
    ].drop_duplicates(),
    on=["state_key", "district_key"],
    how="left",
    indicator=True
)

unmatched = exact[
    exact["_merge"] == "left_only"
]

results = []

for _, row in unmatched.iterrows():

    state = row["state_key"]

    candidates = boundaries[
        boundaries["state_key"] == state
    ]

    choices = candidates[
        "district_key"
    ].drop_duplicates().tolist()

    matches = process.extract(
        row["district_key"],
        choices,
        scorer=fuzz.ratio,
        limit=3
    )

    for candidate, score, _ in matches:

        original = candidates[
            candidates["district_key"] == candidate
        ].iloc[0]

        results.append({
            "ICRISAT_State": row["State Name"],
            "ICRISAT_District": row["Dist Name"],
            "Candidate_State": original["state_name"],
            "Candidate_District": original["district"],
            "Candidate_Code": original["dtcode"],
            "Similarity": score
        })

df = pd.DataFrame(results)

df.to_csv(OUTPUT, index=False)

print("Unmatched districts:", len(unmatched))
print("Candidate records:", len(df))
print("Saved:", OUTPUT)

print(df.to_string(index=False))