import json
import re
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

BOUNDARY_PATH = ROOT / "boundary_coordinates/district_nwic.GeoJSON"
CROSSWALK_PATH = ROOT / "main/geography/icrisat_nwic_crosswalk.csv"
RESULTS_DIR = ROOT / "main/clustering/results"
OUTPUT_PATH = ROOT / "main/geography/district_boundaries_map.geojson"

CROPS = {
    "RICE": "rice",
    "CHICKPEA": "chickpea",
    "GROUNDNUT": "groundnut",
    "PEARL MILLET": "pearl_millet",
    "SUGARCANE": "sugarcane",
}


def normalize(value):
    if pd.isna(value):
        return ""

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).strip().lower()
    )


def load_boundaries():
    with open(BOUNDARY_PATH, encoding="utf-8") as file:
        geojson = json.load(file)

    code_lookup = {}
    name_lookup = {}
    duplicate_codes = []
    duplicate_names = []

    for index, feature in enumerate(geojson["features"]):
        properties = feature["properties"]

        state = normalize(properties["state_name"])
        district = normalize(properties["district"])
        code = str(properties["dtcode"]).strip()

        code_key = (state, code)
        name_key = (state, district)

        if code_key in code_lookup:
            duplicate_codes.append((code_key, index, properties.get("district")))
        code_lookup.setdefault(code_key, []).append(index)

        if name_key in name_lookup:
            duplicate_names.append((name_key, index, properties.get("dtcode")))
        name_lookup.setdefault(name_key, []).append(index)

    if duplicate_codes:
        print(f"Warning: {len(duplicate_codes)} duplicate (state, code) entries:")
        for key, idx, raw_dist in duplicate_codes:
            print(f"  {key} -> feature #{idx} (district={raw_dist!r})")

    if duplicate_names:
        print(f"Warning: {len(duplicate_names)} duplicate (state, district) entries:")
        for key, idx, raw_code in duplicate_names:
            print(f"  {key} -> feature #{idx} (dtcode={raw_code!r})")

    return geojson, code_lookup, name_lookup


def build_crosswalk_mapping(code_lookup, name_lookup):
    crosswalk = pd.read_csv(CROSSWALK_PATH, dtype=str)

    crosswalk = crosswalk[
        crosswalk["Match_Status"].str.lower() == "approved"
    ].copy()

    mapping = {}
    match_types = {"code": 0, "name": 0}

    for _, row in crosswalk.iterrows():
        state = normalize(row["ICRISAT_State"])
        district = normalize(row["ICRISAT_District"])
        nwic_district = normalize(row["NWIC_Districts"])
        nwic_code = str(row["NWIC_Codes"]).strip()

        key = (state, district)

        if key in mapping:
            raise ValueError(f"Duplicate ICRISAT crosswalk entry: {key}")

        # First preference: NWIC code within the correct state.
        boundary_indices = code_lookup.get((state, nwic_code))

        if boundary_indices:
            match_types["code"] += 1
        else:
            # Fallback: normalized state and NWIC district name.
            boundary_indices = name_lookup.get((state, nwic_district))

            if not boundary_indices:
                raise ValueError(
                    f"No boundary match for "
                    f"{row['ICRISAT_State']} / {row['ICRISAT_District']}"
                )

            match_types["name"] += 1

        mapping[key] = list(boundary_indices)

    print("Crosswalk mappings:", len(mapping))
    print("Code matches:", match_types["code"])
    print("Name fallback matches:", match_types["name"])

    return mapping


def attach_crop_clusters(geojson, mapping):
    for feature in geojson["features"]:
        feature["properties"]["icrisat_state"] = None
        feature["properties"]["icrisat_district"] = None
        feature["properties"]["crop_clusters"] = {}

    # Attach ICRISAT identity to matched polygons.
    for (state, district), indices in mapping.items():
        for index in indices:
            properties = geojson["features"][index]["properties"]
            properties["icrisat_state"] = state
            properties["icrisat_district"] = district

    # Attach each crop's clustering results.
    for crop, filename in CROPS.items():
        path = RESULTS_DIR / f"final_{filename}_labelled_districts.csv"

        df = pd.read_csv(path)

        mapped_count = 0

        for _, row in df.iterrows():
            key = (
                normalize(row["State Name"]),
                normalize(row["Dist Name"])
            )

            if key not in mapping:
                raise ValueError(
                    f"Missing crosswalk mapping for {crop}: {key}"
                )

            indices = mapping[key]
            cluster_payload = {
                "cluster": int(row["cluster"]),
                "cluster_name": str(row["cluster_name"]),
                "mean_yield": float(row["mean_yield"]),
                "yield_cv": float(row["detrended_yield_cv"]),
                "yield_trend_slope": float(row["yield_trend_slope"]),
                "rain_mean": float(row["rain_mean"]),
                "rain_cv": float(row["rain_cv"]),
                "temp_mean": float(row["temp_mean"]),
                "solar_mean": float(row["solar_mean"]),
                "rain_yield_corr": float(row["rain_yield_corr"]),
                "n_years": int(row["n_years"]),
            }

            for index in indices:
                properties = geojson["features"][index]["properties"]
                properties["crop_clusters"][crop] = dict(cluster_payload)

            mapped_count += 1

        print(f"{crop:15} mapped: {mapped_count:3} / {len(df)}")


def main():
    geojson, code_lookup, name_lookup = load_boundaries()

    mapping = build_crosswalk_mapping(
        code_lookup,
        name_lookup
    )

    attach_crop_clusters(geojson, mapping)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(geojson, file, ensure_ascii=False)

    print("\n========== FINAL GEOJSON ==========")
    print("Features:", len(geojson["features"]))
    print("Output:", OUTPUT_PATH)


if __name__ == "__main__":
    main()