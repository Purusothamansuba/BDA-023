from pathlib import Path
import sys
import pandas as pd
from sklearn.metrics import adjusted_rand_score
from pyspark.sql import SparkSession
from pyspark.ml.feature import VectorAssembler, StandardScaler
from pyspark.ml.clustering import KMeans
from pyspark.ml.evaluation import ClusteringEvaluator

sys.path.insert(0, str(Path("config").resolve()))
from season_config import FINAL_K_BY_CROP

BASE = Path(".")
FEAT_PATH = BASE / "combined dataset/data/icrisat_district_crop_features_v1.parquet"
OUT_DIR = BASE / "combined dataset/clustering"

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

SEEDS_A = [42, 101, 202, 303, 404, 505, 606, 707, 808, 909]
SEEDS_B = [11, 22, 33, 44, 55, 66, 77, 88, 99, 110]


def select_uncorrelated_features(df_crop: pd.DataFrame, cols: list[str], threshold: float = 0.85) -> list[str]:
    corr = df_crop[cols].corr().abs()
    dropped = set()
    for i in range(len(cols)):
        if cols[i] in dropped:
            continue
        for j in range(i + 1, len(cols)):
            if cols[j] not in dropped and float(corr.iloc[i, j]) > threshold:
                dropped.add(cols[j])
    return [c for c in cols if c not in dropped]


def fit_best_of_10(scaled_sdf, k: int, seeds: list[int]):
    best_model = None
    best_wssse = float("inf")
    for s in seeds:
        m = KMeans(k=k, seed=s, featuresCol="features", predictionCol="cluster").fit(scaled_sdf)
        w = float(m.summary.trainingCost)
        if w < best_wssse:
            best_wssse = w
            best_model = m
    return best_model, best_wssse


def name_cluster_by_rule(row: pd.Series, med_y: float, med_cv: float, med_corr: float) -> str:
    y_lbl = "High yield" if row["mean_yield"] >= med_y else "Low-moderate yield"
    cv_lbl = "stable" if row["detrended_yield_cv"] <= med_cv else "volatile"
    r_lbl = "rainfall-dependent" if row["rain_yield_corr"] >= max(0.20, med_corr) else "weak rainfall link"
    return f"{y_lbl}, {cv_lbl}, {r_lbl}"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    spark = (
        SparkSession.builder
        .appName("BDA-023 Final Best-of-10 Clustering")
        .master("local[*]")
        .config("spark.driver.memory", "4g")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    pdf_all = pd.read_parquet(FEAT_PATH)
    evaluator = ClusteringEvaluator(featuresCol="features", predictionCol="cluster", metricName="silhouette")

    for crop, k in FINAL_K_BY_CROP.items():
        slug = crop.lower().replace(" ", "_")
        sub_pdf = pdf_all[pdf_all["Crop"] == crop].copy()
        kept_cols = select_uncorrelated_features(sub_pdf, CANDIDATE_FEATURES, threshold=0.85)

        med_y = float(sub_pdf["mean_yield"].median())
        med_cv = float(sub_pdf["detrended_yield_cv"].median())
        med_corr = float(sub_pdf["rain_yield_corr"].median())

        sdf = spark.createDataFrame(sub_pdf)
        vec = VectorAssembler(inputCols=kept_cols, outputCol="raw_features").transform(sdf)
        scaled = StandardScaler(inputCol="raw_features", outputCol="features", withMean=True, withStd=True).fit(vec).transform(vec)
        scaled.cache()

        best_model, best_wssse = fit_best_of_10(scaled, k, SEEDS_A)
        pred_sdf = best_model.transform(scaled)
        sil = float(evaluator.evaluate(pred_sdf))
        pred_pdf = pred_sdf.drop("raw_features", "features").toPandas()

        if crop == "RICE":
            best_b, _ = fit_best_of_10(scaled, k, SEEDS_B)
            pred_b = best_b.transform(scaled).select("cluster").toPandas()["cluster"]
            ari = adjusted_rand_score(pred_pdf["cluster"], pred_b)
            print(f"RICE best-of-10 ARI (SEEDS_A vs SEEDS_B): {ari:.4f}")

        scaled.unpersist()

        prof = pred_pdf.groupby("cluster", as_index=False)[kept_cols].mean()
        counts = pred_pdf.groupby("cluster").size().rename("n_districts")
        top_states = pred_pdf.groupby("cluster")["State Name"].apply(
            lambda s: ", ".join([f"{st}({cnt})" for st, cnt in s.value_counts().head(3).items()])
        ).rename("top_states")
        prof = prof.merge(counts, on="cluster").merge(top_states, on="cluster")
        prof["cluster_name"] = prof.apply(lambda r: name_cluster_by_rule(r, med_y, med_cv, med_corr), axis=1)
        prof.insert(0, "k", k)
        prof.insert(0, "Crop", crop)

        name_map = dict(zip(prof["cluster"], prof["cluster_name"]))
        pred_pdf["cluster_name"] = pred_pdf["cluster"].map(name_map)
        pred_pdf["k"] = k

        prof.to_csv(OUT_DIR / f"final_{slug}_profiles.csv", index=False)
        pred_pdf.to_csv(OUT_DIR / f"final_{slug}_labelled_districts.csv", index=False)

        print(f"\n=== {crop} (k={k}, WSSSE={best_wssse:.2f}, Silhouette={sil:.4f}) ===")
        if crop in ("CHICKPEA", "PEARL MILLET", "SUGARCANE"):
            print(prof.round(3).to_string(index=False))

    spark.stop()


if __name__ == "__main__":
    main()
