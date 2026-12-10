from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(".")
SOURCE_PATH = BASE / "data/processed/ICRISAT/icrisat_model_features.parquet"

OUT_ROOT = BASE / "combined dataset"
DATA_DIR = OUT_ROOT / "data"
TEXT_DIR = OUT_ROOT / "text"
VIS_DIR = OUT_ROOT / "visualization"

FINAL_DATASET_PATH = DATA_DIR / "icrisat_imd_nasa_final_dataset.parquet"

YIELD_COLS = [
    "RICE YIELD (Kg per ha)",
    "PEARL MILLET YIELD (Kg per ha)",
    "CHICKPEA YIELD (Kg per ha)",
    "GROUNDNUT YIELD (Kg per ha)",
    "SUGARCANE YIELD (Kg per ha)",
]


def ensure_dirs() -> None:
    for d in (DATA_DIR, TEXT_DIR, VIS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def save_final_dataset(df: pd.DataFrame) -> None:
    df.to_parquet(FINAL_DATASET_PATH, index=False)


def write_text_analysis(df: pd.DataFrame) -> None:
    lines = []
    lines.append("FINAL COMBINED DATASET ANALYSIS (ICRISAT + IMD + NASA POWER)")
    lines.append("=" * 64)
    lines.append(f"Final dataset path : {FINAL_DATASET_PATH}")
    lines.append(f"Total rows         : {len(df):,}")
    lines.append(f"Total columns      : {df.shape[1]}")

    year_col = next((c for c in ["Year", "year", "year_int", "crop_year"] if c in df.columns), None)
    if year_col:
        yrs = pd.to_numeric(df[year_col], errors="coerce").dropna()
        if not yrs.empty:
            lines.append(f"Year range         : {int(yrs.min())} - {int(yrs.max())}")

    state_col = next((c for c in ["ICRISAT_State", "State Name", "state_name"] if c in df.columns), None)
    dist_col = next((c for c in ["ICRISAT_District", "Dist Name", "district"] if c in df.columns), None)
    if state_col:
        lines.append(f"Unique states      : {df[state_col].nunique(dropna=True)}")
    if dist_col:
        lines.append(f"Unique districts   : {df[dist_col].nunique(dropna=True)}")

    imd_cols = [c for c in df.columns if c.startswith("imd_")]
    nasa_cols = [c for c in df.columns if c.startswith("nasa_")]
    lines.append(f"IMD feature cols   : {len(imd_cols)}")
    lines.append(f"NASA feature cols  : {len(nasa_cols)}")

    lines.append("\n1. YIELD TARGET COVERAGE & SUMMARY STATS")
    lines.append("-" * 64)
    for col in YIELD_COLS:
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            pct = len(s) / max(len(df), 1) * 100.0
            lines.append(
                f"  {col:30s} | non-null={len(s):5d} ({pct:5.1f}%) | "
                f"mean={s.mean():8.1f} | median={s.median():8.1f} | std={s.std():8.1f}"
            )

    lines.append("\n2. KEY CLIMATE SUMMARY STATS")
    lines.append("-" * 64)
    key_climate = [
        c
        for c in [
            "imd_total_rainfall_mm_kharif",
            "imd_total_rainfall_mm_rabi",
            "imd_total_rainfall_mm_summer",
            "nasa_precip_total_mm",
            "nasa_t2m_mean",
            "nasa_t2m_max_abs",
            "nasa_solar_mean",
        ]
        if c in df.columns
    ]
    for col in key_climate:
        s = pd.to_numeric(df[col], errors="coerce").dropna()
        lines.append(
            f"  {col:30s} | non-null={len(s):5d} | "
            f"mean={s.mean():8.2f} | min={s.min():8.2f} | max={s.max():8.2f}"
        )

    lines.append("\n3. TOP CORRELATIONS WITH EACH CROP YIELD (NUMERIC FEATURES)")
    lines.append("-" * 64)
    num_df = df.select_dtypes(include=[np.number])
    for target in YIELD_COLS:
        if target not in num_df.columns:
            continue
        corrs = (
            num_df.corr(numeric_only=True)[target]
            .drop(labels=[target], errors="ignore")
            .dropna()
        )
        top_pos = corrs.sort_values(ascending=False).head(5)
        lines.append(f"  [{target}]")
        for feat, val in top_pos.items():
            lines.append(f"    + {feat:36s}: {val:+.3f}")

    (TEXT_DIR / "dataset_summary.txt").write_text("\n".join(lines), encoding="utf-8")

    # Missingness table
    null_pct = (df.isna().mean() * 100.0).sort_values(ascending=False).reset_index()
    null_pct.columns = ["column", "missing_pct"]
    null_pct.to_csv(TEXT_DIR / "column_missingness.csv", index=False)


def generate_visualizations(df: pd.DataFrame) -> None:
    # 1. Mean yield across the 5 crops
    present_yields = [c for c in YIELD_COLS if c in df.columns]
    if present_yields:
        means = [pd.to_numeric(df[c], errors="coerce").mean() for c in present_yields]
        labels = [c.replace(" YIELD (Kg per ha)", "") for c in present_yields]
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.barh(labels[::-1], means[::-1], color="#2b6cb0")
        ax.set_xlabel("Mean Yield (Kg per ha)")
        ax.set_title("Mean Crop Yield in Final Combined Dataset")
        plt.tight_layout()
        plt.savefig(VIS_DIR / "mean_crop_yields.png", dpi=150)
        plt.close(fig)

    # 2. Yearly record count & mean NASA temperature trend
    year_col = next((c for c in ["Year", "year", "year_int", "crop_year"] if c in df.columns), None)
    if year_col:
        yr_counts = (
            pd.to_numeric(df[year_col], errors="coerce")
            .dropna()
            .astype(int)
            .value_counts()
            .sort_index()
        )
        fig, ax = plt.subplots(figsize=(9, 4.5))
        ax.plot(yr_counts.index, yr_counts.values, marker="o", color="#2f855a")
        ax.set_xlabel("Year")
        ax.set_ylabel("Record Count")
        ax.set_title("Records per Year in Final Combined Dataset")
        ax.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(VIS_DIR / "records_by_year.png", dpi=150)
        plt.close(fig)

    # 3. IMD seasonal rainfall distribution (Kharif, Rabi, Summer)
    season_rain_cols = [
        c
        for c in [
            "imd_total_rainfall_mm_kharif",
            "imd_total_rainfall_mm_rabi",
            "imd_total_rainfall_mm_summer",
        ]
        if c in df.columns
    ]
    if season_rain_cols:
        data_to_plot = [pd.to_numeric(df[c], errors="coerce").dropna().to_numpy() for c in season_rain_cols]
        s_labels = [c.replace("imd_total_rainfall_mm_", "").capitalize() for c in season_rain_cols]
        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        ax.boxplot(data_to_plot, tick_labels=s_labels, showfliers=False)
        ax.set_ylabel("Seasonal Rainfall (mm)")
        ax.set_title("IMD Seasonal Rainfall Distribution Across Records")
        ax.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(VIS_DIR / "imd_seasonal_rainfall_boxplot.png", dpi=150)
        plt.close(fig)


def main() -> None:
    ensure_dirs()
    df = pd.read_parquet(SOURCE_PATH)
    save_final_dataset(df)
    write_text_analysis(df)
    generate_visualizations(df)
    print(f"Saved final dataset -> {FINAL_DATASET_PATH}")
    print(f"Wrote text outputs  -> {TEXT_DIR}")
    print(f"Wrote charts        -> {VIS_DIR}")


if __name__ == "__main__":
    main()