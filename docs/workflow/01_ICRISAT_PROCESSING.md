# 01. ICRISAT Processing

- **Scripts**: `scripts/ICRISAT/ICRISAT_spark_cleaning.py`
- **Input**: `data/raw/ICRISAT/`
- **Logic**: Loads raw ICRISAT data in PySpark, strips column names, converts `-1` sentinel values to `NULL`, filters to 1990–2015, and outputs cleaned parquet and district coverage tables.
