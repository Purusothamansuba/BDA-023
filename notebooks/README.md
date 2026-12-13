# BDA-023 Jupyter Notebooks

This directory contains reproducible notebooks demonstrating the complete analytical workflow of **BDA-023: Yield Stability Segmentation**.

## Notebook Index

| Notebook | Description |
| :--- | :--- |
| `01_dataset_exploration.ipynb` | Loads the combined ICRISAT + IMD + NASA POWER dataset, inspects dimensions, data types, missingness, duplicates, and summary statistics. |
| `02_data_preprocessing.ipynb` | Demonstrates data cleaning, `-1` sentinel handling, district crosswalk mapping, and crop-season panel construction. |
| `03_exploratory_data_analysis.ipynb` | Explores crop yield distributions, year-wise trends (1990–2015), rainfall distributions, and climate-yield correlations. |
| `04_feature_engineering.ipynb` | Computes district-level yield stability metrics (mean yield, detrended CV, trend slope) and climate sensitivity features. |
| `05_crop_clustering.ipynb` | Demonstrates feature scaling, K selection (Elbow & Silhouette), K-Means clustering, and cluster profile interpretation. |
| `06_modeling_and_evaluation.ipynb` | Baseline yield prediction & stability evaluation using time-aware train/test splitting, metrics, and residual analysis. |

## Running the Notebooks

1. Activate your Python environment with `pandas`, `numpy`, `matplotlib`, `seaborn`, `scikit-learn`, `pyarrow`, and `jupyter`.
2. Launch Jupyter from the repository root:
   ```bash
   jupyter notebook notebooks/
   ```
