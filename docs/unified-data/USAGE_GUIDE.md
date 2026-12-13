# Usage Guide — BDA-023 Unified Dataset

```python
import pandas as pd

# Load the unified dataset
df = pd.read_parquet("combined dataset/data/icrisat_imd_nasa_final_dataset.parquet")
print(df.shape)

# Filter for a specific state and year range
tn = df[(df["State Name"] == "Tamil Nadu") & (df["Year"].between(2000, 2015))]
print(tn[["Dist Name", "Year", "RICE YIELD (Kg per ha)", "imd_total_rainfall_mm_kharif"]].head())
```
