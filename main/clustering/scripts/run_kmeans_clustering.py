from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pyspark.sql import SparkSession
from pyspark.ml.feature import VectorAssembler, StandardScaler
from pyspark.ml.clustering import KMeans
from pyspark.ml.evaluation import ClusteringEvaluator

BASE = Path(".")
FEAT_PATH = BASE / "combined dataset/data/icrisat_district_crop_features_v1.parquet"
OUT_DIR = BASE / "combined dataset/clustering"
VIZ_DIR = BASE / "combined dataset/visualization"

CANDIDATE_FEATURES = [
    "mean_yield",
    "detrended_yield_cv",
    "yield_trend_slope",
    "worst_year_drop_pct",
    "rain_mean",
    "rain_cv",
    "temp_mean",
    "hot_days_mean",
    "solar_mean",
    "rain_yield_corr",
    "drought_year_yield_drop",
]

CROP_K_MAX = {
    "RICE": 10,
    "CHICKPEA": 10,
    "GROUNDNUT": 6,
    "PEARL MILLET": 6,
    "SUGARCANE": 6,
}


def select_uncorrelated_features(df_crop: pd.DataFrame, cols: list[str], threshold: float = 0.85) -> tuple[list[str], list[tuple[str, str, float]]]:
    corr = df_crop[cols].corr().abs()
    dropped = set()
    dropped_pairs = []
    for i in range(len(cols)):
        if cols[i] in dropped:
            continue
        for j in range(i + 1, len(cols)):
            if cols[j] in dropped:
                continue
            r_val = float(corr.iloc[i, j])
            if r_val > threshold:
                dropped.add(cols[j])
                dropped_pairs.append((cols[i], cols[j], round(r_val, 3)))
    kept = [c for c in cols if c not in dropped]
    return kept, dropped_pairs


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    VIZ_DIR.mkdir(parents=True, exist_ok=True)

    spark = (
        SparkSession.builder
        .appName("BDA-023 Yield Stability K-Means")
        .master("local[*]")
        .config("spark.driver.memory", "4g")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    pdf_all = pd.read_parquet(FEAT_PATH)
    evaluator = ClusteringEvaluator(featuresCol="features", predictionCol="cluster", metricName="silhouette")

    all_metrics = []

    for crop, k_max in CROP_K_MAX.items():
        slug = crop.lower().replace(" ", "_")
        sub_pdf = pdf_all[pdf_all["Crop"] == crop].copy()
        kept_cols, dropped_pairs = select_uncorrelated_features(sub_pdf, CANDIDATE_FEATURES, threshold=0.85)
        print(f"\n=== {crop} (n={len(sub_pdf)} districts, k=2..{k_max}) ===")
        print(f"  Dropped (>0.85 corr): {dropped_pairs}")
        print(f"  Clustering features ({len(kept_cols)}): {kept_cols}")

        sdf = spark.createDataFrame(sub_pdf)
        vec = VectorAssembler(inputCols=kept_cols, outputCol="raw_features").transform(sdf)
        scaled = StandardScaler(inputCol="raw_features", outputCol="features", withMean=True, withStd=True).fit(vec).transform(vec)
        scaled.cache()

        crop_metrics = []
        labelled_frames = []
        profile_frames = []

        for k in range(2, k_max + 1):
            model = KMeans(k=k, seed=42, featuresCol="features", predictionCol="cluster").fit(scaled)
            pred_sdf = model.transform(scaled)
            wssse = float(model.summary.trainingCost)
            sil = float(evaluator.evaluate(pred_sdf))

            crop_metrics.append({"Crop": crop, "k": k, "WSSSE": wssse, "Silhouette": sil})
            all_metrics.append({"Crop": crop, "k": k, "WSSSE": wssse, "Silhouette": sil})
            print(f"  k={k:2d} | WSSSE={wssse:8.2f} | Silhouette={sil:.4f}")

            pred_pdf = pred_sdf.drop("raw_features", "features").toPandas()
            pred_pdf["k"] = k
            labelled_frames.append(pred_pdf)

            # Profile table per cluster
            prof = pred_pdf.groupby("cluster", as_index=False)[kept_cols].mean()
            counts = pred_pdf.groupby("cluster").size().rename("n_districts")
            top_states = pred_pdf.groupby("cluster")["State Name"].apply(
                lambda s: ", ".join([f"{st}({cnt})" for st, cnt in s.value_counts().head(3).items()])
            ).rename("top_states")
            prof = prof.merge(counts, on="cluster").merge(top_states, on="cluster")
            prof.insert(0, "k", k)
            prof.insert(0, "Crop", crop)
            profile_frames.append(prof)

        scaled.unpersist()

        # Save per-crop outputs
        m_df = pd.DataFrame(crop_metrics)
        m_df.to_csv(OUT_DIR / f"{slug}_metrics.csv", index=False)
        pd.concat(profile_frames, ignore_index=True).to_csv(OUT_DIR / f"{slug}_cluster_profiles.csv", index=False)
        pd.concat(labelled_frames, ignore_index=True).to_csv(OUT_DIR / f"{slug}_labelled_districts.csv", index=False)

        # Plot WSSSE (Elbow) & Silhouette
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
        ax1.plot(m_df["k"], m_df["WSSSE"], marker="o")
        ax1.set_title(f"{crop}: Elbow (WSSSE)")
        ax1.set_xlabel("k")
        ax1.set_ylabel("WSSSE")
        ax1.grid(True, alpha=0.3)

        ax2.plot(m_df["k"], m_df["Silhouette"], marker="o", color="darkorange")
        ax2.set_title(f"{crop}: Silhouette Score")
        ax2.set_xlabel("k")
        ax2.set_ylabel("Silhouette")
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(VIZ_DIR / f"clustering_{slug}_metrics.png", dpi=150)
        plt.close(fig)

    pd.DataFrame(all_metrics).to_csv(OUT_DIR / "all_crops_kmeans_metrics.csv", index=False)
    spark.stop()
    print(f"\nSaved all clustering outputs -> {OUT_DIR} and plots -> {VIZ_DIR}")


if __name__ == "__main__":
    main()
