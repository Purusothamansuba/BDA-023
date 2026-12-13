# Testing Report — BDA-023

**Date:** 2026-12-12  
**Environment:** Windows, Python (Anaconda 3), Node.js / npm

---

## 1. Summary

| Component | Test Scope | Status | Notes |
| :--- | :--- | :--- | :--- |
| Backend (`FastAPI`) | Module import, dataset loading, 7 API endpoints + 404 handling | **PASS** | All endpoints returned HTTP 200 (and 404 for invalid crop) |
| Frontend (`Vite` + `React`) | Dependency installation (`npm install`), production build (`npm run build`) | **PASS** (after `npm install`) | Initial `vite` binary was missing/incompatible until `npm install` was run |
| Data Pipeline Scripts | PySpark / NetCDF / NASA POWER raw scripts | **NOT EXECUTED** | Pre-built processed parquets & clustering results are already present in `main/data/` and `main/clustering/` |

---

## 2. Backend API Tests

Executed via `FastAPI` `TestClient` against `main/app/backend/main.py`:

```powershell
python -c "
import sys
sys.path.insert(0, 'main/app/backend')
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)
for path in ['/api/health', '/api/overview', '/api/crops/RICE', '/api/climate/RICE', '/api/districts?crop=RICE', '/api/geography/RICE']:
    r = client.get(path)
    print(path, r.status_code, len(r.content))
r_bad = client.get('/api/crops/INVALID')
print('/api/crops/INVALID', r_bad.status_code)
dists = client.get('/api/districts?crop=RICE').json()
if dists:
    d = dists[0]
    r_det = client.get(f'/api/districts/RICE/{d[\"State Code\"]}/{d[\"Dist Code\"]}')
    print('district detail', r_det.status_code, len(r_det.json().get('time_series', [])))
"
```

### Results
- `/api/health` → `200 OK` (82 bytes)
- `/api/overview` → `200 OK` (3,590 bytes)
- `/api/crops/RICE` → `200 OK` (208,885 bytes)
- `/api/climate/RICE` → `200 OK` (110,069 bytes)
- `/api/districts?crop=RICE` → `200 OK` (54,016 bytes)
- `/api/geography/RICE` → `200 OK` (1,408,026 bytes)
- `/api/crops/INVALID` → `404 Not Found`
- `/api/districts/RICE/{state_code}/{dist_code}` → `200 OK` (26-year time series)

---

## 3. Frontend Build & Dependency Tests

- **Initial issue:** Running `npm run build` in `main/app/frontend` failed with `'vite' is not recognized as an internal or external command`.
- **Root cause:** `node_modules/.bin` lacked Windows-compatible shims.
- **Fix:** Ran `npm install` in `main/app/frontend` (added 5 packages, removed 5 packages, 0 vulnerabilities).
- **Re-test:** `npm run build` executed to verify production bundle generation.

---

## 4. Data Pipeline & Clustering Scripts

- `scripts/ICRISAT/`, `scripts/IMD/`, `scripts/NASA_POWER/`, and `main/clustering/scripts/` were not re-executed from raw files to avoid overwriting validated datasets and because raw NetCDF/NASA downloads are already processed into `main/data/` and `main/clustering/results/`.
- All processed datasets (`icrisat_district_crop_features_v1.parquet`, `icrisat_crop_season_final_v1.parquet`, `all_crops_kmeans_metrics.csv`, and per-crop `final_*_profiles.csv` / `final_*_labelled_districts.csv`) load cleanly in the backend.
