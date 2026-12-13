# API Documentation — BDA-023

Base URL (local): `http://127.0.0.1:8000`

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Returns service status and supported crops (`RICE`, `GROUNDNUT`, `CHICKPEA`, `PEARL MILLET`, `SUGARCANE`). |
| `GET` | `/api/overview` | Returns global KPIs (`total_districts`, `total_crops`, `total_clusters`, `avg_yield_cv`) and per-crop summaries. |
| `GET` | `/api/crops/{crop}` | Returns `optimal_k`, `silhouette`, `wssse`, `k_curve`, `profiles`, and `districts` for the given crop. Returns `404` if crop is unknown. |
| `GET` | `/api/climate/{crop}` | Returns district-level climate sensitivity points and cluster means. |
| `GET` | `/api/districts?crop={crop}` | Lists districts with `State Code`, `Dist Code`, `State Name`, `Dist Name`, `cluster`, and `cluster_name`. |
| `GET` | `/api/districts/{crop}/{state_code}/{dist_code}` | Returns district info, 1990–2015 `time_series`, and `cluster_peers`. Returns `404` if not found. |
| `GET` | `/api/geography/{crop}` | Returns GeoJSON FeatureCollection with `selected_crop` cluster metadata injected into each feature. |
