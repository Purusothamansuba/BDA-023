# 00. End-to-End Workflow — BDA-023

```mermaid
flowchart TD
    A[ICRISAT Raw CSV] --> B[ICRISAT Spark Cleaning]
    C[NWIC Boundaries] --> D[District Crosswalk & GeoJSON]
    B --> D
    E[IMD NetCDF Rainfall] --> F[Spatial Extraction & Seasonal Agg]
    G[NASA POWER Daily] --> H[Spatial Extraction & Seasonal Agg]
    D --> F
    D --> H
    B --> I[Dataset Integration]
    F --> I
    H --> I
    I --> J[Unified Dataset & Crop-Season Panel]
    J --> K[District-Crop Feature Engineering]
    K --> L[Spark MLlib K-Means Clustering]
    L --> M[FastAPI Backend]
    M --> N[React + Vite Dashboard]
```

1. **Raw Ingestion & Cleaning**: ICRISAT (`-1` → `NULL`), IMD NetCDF, NASA POWER JSON/CSV.
2. **Spatial Mapping**: ICRISAT districts mapped to NWIC polygons (`icrisat_nwic_crosswalk.csv`).
3. **Seasonal Aggregation**: Daily climate aggregated to Kharif, Rabi, and Summer/Annual.
4. **Feature Engineering & Clustering**: District-level stability & climate sensitivity features clustered per crop (`k = 2..10`).
5. **Serving & Visualization**: FastAPI serves pre-computed parquet/CSV/GeoJSON outputs to the React dashboard.
