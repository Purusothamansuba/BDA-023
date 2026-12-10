import os
import json
import time
import requests
import geopandas as gpd
import pandas as pd

from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ==========================================
# CONFIGURATION
# ==========================================

START_DATE = "19900101"
END_DATE = "20151231"

PARAMETERS = [
    "T2M",
    "T2M_MAX",
    "T2M_MIN",
    "ALLSKY_SFC_SW_DWN",
    "PRECTOTCORR"
]

COMMUNITY = "AG"

BOUNDARY_FILE = "boundary_coordinates/district_nwic.GeoJSON"

OUTPUT_DIR = Path("data/raw/NASA_POWER")
JSON_DIR = OUTPUT_DIR / "json"
CSV_FILE = OUTPUT_DIR / "nasa_power_daily.csv"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
JSON_DIR.mkdir(parents=True, exist_ok=True)

API_URL = (
    "https://power.larc.nasa.gov/api/temporal/daily/point"
)

# ==========================================
# HTTP SESSION
# ==========================================

session = requests.Session()

retry = Retry(
    total=5,
    backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"]
)

session.mount(
    "https://",
    HTTPAdapter(max_retries=retry)
)

# ==========================================
# LOAD DISTRICT BOUNDARIES
# ==========================================

print("Loading district boundaries...")

gdf = gpd.read_file(BOUNDARY_FILE)

print("Boundary columns:")
print(gdf.columns.tolist())

if gdf.crs is None:
    raise ValueError("Boundary CRS is missing.")

# Convert to geographic coordinates
gdf = gdf.to_crs("EPSG:4326")

# Representative points are guaranteed to lie
# inside their respective polygons.
points = gdf.geometry.representative_point()

gdf["latitude"] = points.y
gdf["longitude"] = points.x

# ==========================================
# GRID LOCATION DEDUPLICATION
# ==========================================

# Approximate 0.5-degree grid grouping.
# Verify actual POWER grid coordinates from
# returned API metadata before finalizing.

gdf["grid_lat"] = (
    gdf["latitude"] * 2
).round() / 2

gdf["grid_lon"] = (
    gdf["longitude"] * 2
).round() / 2

locations = gdf[
    ["grid_lat", "grid_lon"]
].drop_duplicates()

print("\nDistrict count:", len(gdf))
print("Approximate unique locations:", len(locations))

# ==========================================
# DOWNLOAD FUNCTION
# ==========================================

def download_location(latitude, longitude):

    filename = (
        f"lat_{latitude:.2f}_lon_{longitude:.2f}.json"
    )

    filepath = JSON_DIR / filename

    if filepath.exists():
        print("Already downloaded:", filename)
        return

    params = {
        "parameters": ",".join(PARAMETERS),
        "community": COMMUNITY,
        "longitude": longitude,
        "latitude": latitude,
        "start": START_DATE,
        "end": END_DATE,
        "format": "JSON",
        "time-standard": "UTC"
    }

    print(
        f"Downloading: {latitude}, {longitude}"
    )

    response = session.get(
        API_URL,
        params=params,
        timeout=180
    )

    response.raise_for_status()

    data = response.json()

    # Save original API response
    with open(filepath, "w") as f:
        json.dump(data, f)

    time.sleep(1)


# ==========================================
# DOWNLOAD ALL UNIQUE LOCATIONS
# ==========================================

total = len(locations)

for index, row in enumerate(
    locations.itertuples(index=False),
    start=1
):

    print(f"\n[{index}/{total}]")

    download_location(
        row.grid_lat,
        row.grid_lon
    )

# ==========================================
# JSON TO DATAFRAME
# ==========================================

print("\nCombining downloaded datasets...")

frames = []

for filepath in JSON_DIR.glob("*.json"):

    with open(filepath) as f:
        data = json.load(f)

    properties = data["properties"]

    parameters = properties["parameter"]

    records = {}

    for parameter, values in parameters.items():

        for date, value in values.items():

            records.setdefault(
                date,
                {"DATE": pd.to_datetime(date)}
            )

            records[date][parameter] = value

    df = pd.DataFrame(records.values())

    # Preserve grid coordinates
    coordinates = properties.get("geometry", {})

    header = properties.get("header", {})

    df["LATITUDE"] = header.get("latitude")
    df["LONGITUDE"] = header.get("longitude")

    frames.append(df)

# ==========================================
# SAVE COMBINED CSV
# ==========================================

if frames:

    final_df = pd.concat(
        frames,
        ignore_index=True
    )

    final_df = final_df.sort_values(
        ["LATITUDE", "LONGITUDE", "DATE"]
    )

    final_df.to_csv(
        CSV_FILE,
        index=False
    )

    print("\nNASA POWER DOWNLOAD COMPLETED")

    print("Total records:", len(final_df))
    print("Total locations:", final_df[
        ["LATITUDE", "LONGITUDE"]
    ].drop_duplicates().shape[0])

    print("Output:", CSV_FILE)

else:
    print("No data downloaded.")