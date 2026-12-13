# Integration Methodology — BDA-023

1. **Spatial Alignment**: ICRISAT districts are mapped to NWIC polygons via `icrisat_nwic_crosswalk.csv`.
2. **Temporal Alignment**: Daily IMD and NASA POWER records (1990–2015) are aggregated to Indian agricultural seasons (`Kharif`, `Rabi`, `Summer`).
3. **Joining**: Seasonal climate aggregates are joined onto ICRISAT district-year records using normalized `(State Name, Dist Name, Year)` keys.
