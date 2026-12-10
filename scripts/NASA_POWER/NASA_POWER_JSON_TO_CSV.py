import re
import json
import pandas as pd
from pathlib import Path

JSON_DIR = Path("data/raw/NASA_POWER/json")

frames = []

for filepath in JSON_DIR.glob("*.json"):

    with open(filepath) as f:
        data = json.load(f)

    properties = data["properties"]
    parameters = properties["parameter"]

    # Extract actual coordinates from API response
    geometry = data.get("geometry", {})
    coordinates = geometry.get("coordinates", [])

    if len(coordinates) >= 2:
        longitude, latitude = coordinates[:2]
    else:
        # Fallback to requested coordinates in filename
        match = re.search(
            r"lat_([-0-9.]+)_lon_([-0-9.]+)",
            filepath.name
        )

        if not match:
            print("Skipping:", filepath.name)
            continue

        latitude = float(match.group(1))
        longitude = float(match.group(2))

    records = {}

    for parameter, values in parameters.items():

        for date, value in values.items():

            records.setdefault(
                date,
                {"DATE": pd.to_datetime(date)}
            )

            records[date][parameter] = value

    df = pd.DataFrame(records.values())

    df["LATITUDE"] = latitude
    df["LONGITUDE"] = longitude

    frames.append(df)

final_df = pd.concat(frames, ignore_index=True)

final_df = final_df.sort_values(
    ["LATITUDE", "LONGITUDE", "DATE"]
)

final_df.to_csv(
    "data/raw/NASA_POWER/nasa_power_daily.csv",
    index=False
)

print("Shape:", final_df.shape)
print("Unique locations:",
      final_df[["LATITUDE", "LONGITUDE"]].drop_duplicates().shape[0])

print(final_df.head())