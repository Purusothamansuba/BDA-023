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


def eval_subset(df: pd.DataFrame, cols: list[str], year_col: str, target: str) -> dict:
    sub = df[df[target].notna() & df[year_col].notna()].copy()
    y = pd.to_numeric(sub[target], errors="coerce").to_numpy(dtype=float)
    yr = pd.to_numeric(sub[year_col], errors="coerce").to_numpy()
    mask = np.isfinite(y) & np.isfinite(yr)
    sub = sub.iloc[mask].reset_index(drop=True)
    y, yr = y[mask], yr[mask]

    tr = yr <= 2010
    te = yr >= 2011

    num_cols = [c for c in cols if is_numeric_dtype(sub[c]) and sub[c].notna().any()]
    cat_cols = [c for c in cols if c not in num_cols and sub[c].notna().any()]
    for c in cat_cols:
        sub[c] = sub[c].where(sub[c].notna(), np.nan).astype(str)
        sub.loc[sub[c] == "nan", c] = np.nan

    use = num_cols + cat_cols
    prep = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
    ])
    model = Pipeline([
        ("prep", prep),
        ("reg", HistGradientBoostingRegressor(max_iter=200, learning_rate=0.06, max_depth=8, random_state=42)),
    ])
    model.fit(sub.loc[tr, use], y[tr])
    preds = model.predict(sub.loc[te, use])
    return {
        "rmse": float(np.sqrt(mean_squared_error(y[te], preds))),
        "mae": float(mean_absolute_error(y[te], preds)),
        "r2": float(r2_score(y[te], preds)),
    }


def main() -> None:
    df = pd.read_parquet(DATA_PATH)
    year_col = next(c for c in ["Year", "year", "year_int", "crop_year"] if c in df.columns)
    base_cols = [c for c in df.columns if c not in EXCLUDE_COLS]

    no_prod_area = [c for c in base_cols if not any(k in c.upper() for k in ["PRODUCTION", "AREA"])]
    climate_only = [
        c for c in base_cols
        if c.startswith(("imd_", "nasa_")) or c in {"season_key", year_col}
    ]

    sets = {
        "all_features": base_cols,
        "no_prod_area": no_prod_area,
        "climate_only": climate_only,
    }

    for target in YIELD_COLS:
        if target not in df.columns:
            continue
        print(f"\n=== {target} (Test >= 2011) ===")
        for s_name, s_cols in sets.items():
            m = eval_subset(df, s_cols, year_col, target)
            print(f"  {s_name:14s} | RMSE={m['rmse']:7.1f} | MAE={m['mae']:6.1f} | R2={m['r2']:6.3f}")


if __name__ == "__main__":
    main()