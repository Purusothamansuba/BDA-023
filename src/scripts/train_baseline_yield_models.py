from pathlib import Path
import numpy as np
import pandas as pd
from pandas.api.types import is_numeric_dtype
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE = Path(".")
DATA_PATH = BASE / "data/processed/ICRISAT/icrisat_model_features.parquet"
OUT_METRICS = BASE / "data/processed/ICRISAT/baseline_yield_metrics.csv"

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


def get_group_col(df: pd.DataFrame) -> str:
    for c in ["ICRISAT_District", "Dist Name", "district", "State Name", "ICRISAT_State"]:
        if c in df.columns:
            return c
    raise KeyError("No district/state group column found for GroupKFold.")


def evaluate_model(model, X: pd.DataFrame, y: np.ndarray, groups: pd.Series, n_splits: int = 5) -> dict:
    gkf = GroupKFold(n_splits=n_splits)
    oof_preds = np.full(len(y), np.nan, dtype=float)

    for train_idx, val_idx in gkf.split(X, y, groups=groups):
        X_tr, y_tr = X.iloc[train_idx], y[train_idx]
        X_va = X.iloc[val_idx]
        model.fit(X_tr, y_tr)
        oof_preds[val_idx] = model.predict(X_va)

    valid_mask = np.isfinite(oof_preds) & np.isfinite(y)
    y_true = y[valid_mask]
    y_pred = oof_preds[valid_mask]

    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    return {"rmse": rmse, "mae": mae, "r2": r2}


def main() -> None:
    df = pd.read_parquet(DATA_PATH)
    group_col = get_group_col(df)

    feature_cols = [c for c in df.columns if c not in EXCLUDE_COLS]
    num_cols = [c for c in feature_cols if is_numeric_dtype(df[c]) and df[c].notna().any()]
    cat_cols = [c for c in feature_cols if c not in num_cols and df[c].notna().any()]

    # Normalize categorical columns to clean strings so encoders never see mixed types
    for c in cat_cols:
        df[c] = df[c].where(df[c].notna(), np.nan).astype(str)
        df.loc[df[c] == "nan", c] = np.nan

    usable_cols = num_cols + cat_cols
    print(f"Using {len(num_cols)} numeric features and {len(cat_cols)} categorical features: {cat_cols}")

    ridge_prep = ColumnTransformer(
        transformers=[
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
            ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore"))]), cat_cols),
        ]
    )
    ridge_model = Pipeline([("prep", ridge_prep), ("reg", Ridge(alpha=10.0))])

    hgb_prep = ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
        ]
    )
    hgb_model = Pipeline([
        ("prep", hgb_prep),
        ("reg", HistGradientBoostingRegressor(max_iter=200, learning_rate=0.06, max_depth=8, random_state=42)),
    ])

    results = []
    for target in YIELD_COLS:
        if target not in df.columns:
            continue
        sub = df[df[target].notna()].copy()
        y = pd.to_numeric(sub[target], errors="coerce").to_numpy(dtype=float)
        mask = np.isfinite(y)
        sub = sub.iloc[mask].reset_index(drop=True)
        y = y[mask]

        X = sub[usable_cols]
        groups = sub[group_col].astype(str)

        for name, est in [("Ridge", ridge_model), ("HistGBR", hgb_model)]:
            metrics = evaluate_model(est, X, y, groups, n_splits=5)
            results.append({
                "crop": target,
                "model": name,
                "n_rows": len(sub),
                **metrics,
            })
            print(
                f"{target} | {name:7s} | n={len(sub):,} | "
                f"RMSE={metrics['rmse']:.1f} | MAE={metrics['mae']:.1f} | R2={metrics['r2']:.3f}"
            )

    out_df = pd.DataFrame(results)
    out_df.to_csv(OUT_METRICS, index=False)
    print(f"\nSaved metrics -> {OUT_METRICS}")


if __name__ == "__main__":
    main()