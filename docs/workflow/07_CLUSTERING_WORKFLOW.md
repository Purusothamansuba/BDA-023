# 07. Clustering Workflow

- **Scripts**: `main/clustering/scripts/run_kmeans_clustering.py`, `main/clustering/scripts/run_final_clustering.py`
- **Outputs**: `main/clustering/k_selection/all_crops_kmeans_metrics.csv`, `main/clustering/results/final_*_profiles.csv`, `main/clustering/results/final_*_labelled_districts.csv`
- **Logic**: Standardizes district-crop features and fits K-Means (`k = 2..10`), selecting optimal `k` per crop (`FINAL_K_BY_CROP` in `main/config/season_config.py`) using WSSSE and Silhouette Score.
