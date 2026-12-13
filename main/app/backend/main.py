from pathlib import Path
import sys
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd

MAIN_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MAIN_DIR / "config"))
from season_config import FINAL_K_BY_CROP


import json
from copy import deepcopy

GEOJSON_PATH = MAIN_DIR / "geography/district_boundaries_map.geojson"

with open(GEOJSON_PATH, encoding="utf-8") as f:
    DISTRICT_GEOJSON = json.load(f)

app = FastAPI(title="BDA-023 Yield Stability Segmentation API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CROPS = list(FINAL_K_BY_CROP.keys())
CROP_SLUGS = {c: c.lower().replace(" ", "_") for c in CROPS}

# Load static analytical outputs once at startup
FEATURES_DF = pd.read_parquet(MAIN_DIR / "data/features/icrisat_district_crop_features_v1.parquet")
PANEL_DF = pd.read_parquet(MAIN_DIR / "data/crop_panel/icrisat_crop_season_final_v1.parquet")
METRICS_ALL = pd.read_csv(MAIN_DIR / "clustering/k_selection/all_crops_kmeans_metrics.csv")

PROFILES_BY_CROP = {
    c: pd.read_csv(MAIN_DIR / f"clustering/results/final_{slug}_profiles.csv")
    for c, slug in CROP_SLUGS.items()
}
LABELLED_BY_CROP = {
    c: pd.read_csv(MAIN_DIR / f"clustering/results/final_{slug}_labelled_districts.csv")
    for c, slug in CROP_SLUGS.items()
}


def _norm_crop(crop: str) -> str:
    c = crop.strip().upper().replace("_", " ")
    if c not in FINAL_K_BY_CROP:
        raise HTTPException(status_code=404, detail=f"Unknown crop: {crop}")
    return c


@app.get("/api/health")
def health():
    return {"status": "ok", "crops": CROPS}


@app.get("/api/overview")
def get_overview():
    total_districts = int(FEATURES_DF[["State Code", "Dist Code"]].drop_duplicates().shape[0])
    total_clusters = sum(FINAL_K_BY_CROP.values())
    avg_cv = float(FEATURES_DF["detrended_yield_cv"].mean())

    crop_summary = []
    for c in CROPS:
        sub = FEATURES_DF[FEATURES_DF["Crop"] == c]
        prof = PROFILES_BY_CROP[c]
        k = FINAL_K_BY_CROP[c]
        m_row = METRICS_ALL[(METRICS_ALL["Crop"] == c) & (METRICS_ALL["k"] == k)].iloc[0]
        crop_summary.append({
            "crop": c,
            "k": int(k),
            "n_districts": int(len(sub)),
            "mean_yield": round(float(sub["mean_yield"].mean()), 1),
            "mean_cv": round(float(sub["detrended_yield_cv"].mean()), 3),
            "silhouette": round(float(m_row["Silhouette"]), 4),
            "wssse": round(float(m_row["WSSSE"]), 2),
            "clusters": prof[["cluster", "cluster_name", "n_districts", "mean_yield", "detrended_yield_cv"]].to_dict(orient="records"),
        })

    most_stable = min(crop_summary, key=lambda x: x["mean_cv"])
    least_stable = max(crop_summary, key=lambda x: x["mean_cv"])

    return {
        "total_districts": total_districts,
        "total_crops": len(CROPS),
        "total_clusters": int(total_clusters),
        "avg_yield_cv": round(avg_cv, 3),
        "most_stable_crop": most_stable["crop"],
        "least_stable_crop": least_stable["crop"],
        "crops": crop_summary,
    }


@app.get("/api/crops/{crop}")
def get_crop_analysis(crop: str):
    c = _norm_crop(crop)
    k = FINAL_K_BY_CROP[c]
    metrics = METRICS_ALL[METRICS_ALL["Crop"] == c].to_dict(orient="records")
    sel_metric = next((m for m in metrics if m["k"] == k), {})
    profiles = PROFILES_BY_CROP[c].to_dict(orient="records")
    districts = LABELLED_BY_CROP[c].to_dict(orient="records")
    return {
        "crop": c,
        "optimal_k": int(k),
        "silhouette": round(float(sel_metric.get("Silhouette", 0)), 4),
        "wssse": round(float(sel_metric.get("WSSSE", 0)), 2),
        "k_curve": metrics,
        "profiles": profiles,
        "districts": districts,
    }


@app.get("/api/climate/{crop}")
def get_climate_analysis(crop: str):
    c = _norm_crop(crop)
    ldf = LABELLED_BY_CROP[c]
    cols = [
        "State Name", "Dist Name", "cluster", "cluster_name",
        "mean_yield", "detrended_yield_cv", "rain_mean", "rain_cv",
        "temp_mean", "solar_mean", "rain_yield_corr", "drought_year_yield_drop",
    ]
    return {
        "crop": c,
        "points": ldf[cols].round(4).to_dict(orient="records"),
        "cluster_means": PROFILES_BY_CROP[c].round(4).to_dict(orient="records"),
    }


@app.get("/api/districts")
def list_districts(crop: str = "RICE"):
    c = _norm_crop(crop)
    ldf = LABELLED_BY_CROP[c][["State Code", "Dist Code", "State Name", "Dist Name", "cluster", "cluster_name"]].sort_values(["State Name", "Dist Name"])
    return ldf.to_dict(orient="records")


@app.get("/api/districts/{crop}/{state_code}/{dist_code}")
def get_district_detail(crop: str, state_code: int, dist_code: int):
    c = _norm_crop(crop)
    ldf = LABELLED_BY_CROP[c]
    row = ldf[(ldf["State Code"] == state_code) & (ldf["Dist Code"] == dist_code)]
    if row.empty:
        raise HTTPException(status_code=404, detail="District not found for this crop")
    info = row.iloc[0].to_dict()
    cluster_id = int(info["cluster"])
    peers = ldf[ldf["cluster"] == cluster_id][
        ["State Name", "Dist Name", "mean_yield", "detrended_yield_cv", "rain_mean", "rain_yield_corr"]
    ].head(15).round(3).to_dict(orient="records")

    ts = PANEL_DF[
        (PANEL_DF["Crop"] == c) & (PANEL_DF["State Code"] == state_code) & (PANEL_DF["Dist Code"] == dist_code)
    ].sort_values("Agricultural Year")[
        ["Agricultural Year", "Yield (Kg per ha)", "imd_total_rainfall_mm", "nasa_t2m_mean", "nasa_solar_mean"]
    ].round(2).to_dict(orient="records")

    return {
        "district": info,
        "time_series": ts,
        "cluster_peers": peers,
    }


@app.get("/api/geography/{crop}")
def get_geography(crop: str):
    c = _norm_crop(crop)

    geojson = deepcopy(DISTRICT_GEOJSON)

    for feature in geojson["features"]:
        properties = feature["properties"]

        properties["selected_crop"] = (
            properties.get("crop_clusters", {}).get(c)
        )

    return geojson


from pathlib import Path
from fastapi.staticfiles import StaticFiles

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"

if FRONTEND_DIR.exists():
    app.mount(
        "/",
        StaticFiles(directory=str(FRONTEND_DIR), html=True),
        name="frontend"
    )