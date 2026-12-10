from pathlib import Path
import numpy as np
import pandas as pd
from pandas.api.types import is_numeric_dtype
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

BASE = Path(".")
DATA_PATH = BASE / "data/processed/ICRISAT/icrisat_model_features.parquet"

YIELD_COLS = [
    "RICE YIELD (Kg per ha)",
    "PEARL MILLET YIELD (Kg per ha)",
    "CHICKPEA YIELD (Kg per ha)",
    "GROUNDNUT YIELD (Kg per ha)",
    "SUGARCANE YIELD (Kg per ha)",
]

EXCLUDE_COLS = set(YIELD_COLS) | {
    "State Name",
    "state_name",
    "ICRISAT_State",
    "Dist Name",
    "district",
    "ICRISAT_District",
    "NWIC_Codes",
    "Match_Type",
}


def main() -> None:
    df = pd.read_parquet(DATA_PATH)
    feature_cols = [c for c in df.columns if c not in EXCLUDE_COLS]

    # 1. Flag any suspicious feature names that might leak target/outcome info
    suspicious = [c for c in feature_cols if any(k in c.upper() for k in ["YIELD", "PROD", "AREA", "HARVEST"])]
    print("Potentially target/outcome-related feature columns:", suspicious)

    # 2. Check year column for temporal holdout
    year_col = next((c for c in ["Year", "year", "year_int", "crop_year"] if c in df.columns), None)
    if year_col is None:
        print("No year column found for temporal holdout.")
        return

    years = pd.to_numeric(df[year_col], errors="coerce")
    num_cols = [c for c in feature_cols if is_numeric_dtype(df[c]) and df[c].notna().any()]
    cat_cols = [c for c in feature_cols if c not in num_cols and df[c].notna().any()]
    for c in cat_cols:
        df[c] = df[c].where(df[c].notna(), np.nan).astype(str)
        df.loc[df[c] == "nan", c] = np.nan

    usable_cols = num_cols + cat_cols
    prep = ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
        ]
    )

    print("\nTemporal Holdout (Train <= 2010, Test >= 2011):")
    for target in YIELD_COLS:
        if target not in df.columns:
            continue
        sub = df[df[target].notna() & years.notna()].copy()
        y_all = pd.to_numeric(sub[target], errors="coerce").to_numpy(dtype=float)
        yr_all = pd.to_numeric(sub[year_col], errors="coerce").to_numpy()
        mask = np.isfinite(y_all) & np.isfinite(yr_all)
        sub = sub.iloc[mask].reset_index(drop=True)
        y_all = y_all[mask]
        yr_all = yr_all[mask]

        tr_mask = yr_all <= 2010
        te_mask = yr_all >= 2011
        if tr_mask.sum() == 0 or te_mask.sum() == 0:
            continue

        model = Pipeline([
            ("prep", prep),
            ("reg", HistGradientBoostingRegressor(max_iter=200, learning_rate=0.06, max_depth=8, random_state=42)),
        ])
        model.fit(sub.loc[tr_mask, usable_cols], y_all[tr_mask])
        preds = model.predict(sub.loc[te_mask, usable_cols])

        rmse = float(np.sqrt(mean_squared_error(y_all[te_mask], preds)))
        mae = float(mean_absolute_error(y_all[te_mask], preds))
        r2 = float(r2_score(y_all[te_mask], preds))
        print(f"  {target:31s} | test_n={te_mask.sum():5d} | RMSE={rmse:7.1f} | MAE={mae:6.1f} | R2={r2:6.3f}")


if __name__ == "__main__":
    main()
    