# Known Limitations (v1)

1. **Unmatched Districts (67 of 447)**: 67 ICRISAT districts (including 30 in Odisha) could not be matched to NWIC boundary polygons and were excluded from climate extraction and clustering.
2. **Sugarcane Climate Window & Irrigation**: Sugarcane climate uses the calendar year (Jan–Dec) only; rainfall sensitivity is expected to be weak because sugarcane is heavily irrigated and spans 12–18 months.
3. **Linear Detrending Only**: Yield trends are removed using a linear fit per district-crop; non-linear structural shifts (e.g., rapid chickpea expansion) may leave residual trend in the detrended CV.
4. **Unapportioned District Boundaries**: Historical district splits and boundary changes are mapped to static NWIC polygons without area-weighted re-apportionment.
5. **Chickpea Cluster Separation**: Chickpea clusters differ mostly by yield level and volatility rather than rainfall sensitivity.
6. **Moderate Cluster Separation**: Silhouette scores of 0.26 to 0.43 across Rice, Chickpea, Groundnut, and Pearl Millet indicate moderate structure along a continuum rather than sharply separated groups (Sugarcane `k=2` is higher at 0.59).
