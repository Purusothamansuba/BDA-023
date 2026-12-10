from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, lit, explode, array, struct,
    avg, stddev_samp, min as spark_min,
    count, corr, sqrt, greatest, when,
    isnan, abs as spark_abs
)
from pyspark.sql.types import DoubleType
from functools import reduce

# ==========================================
# CONFIGURATION
# ==========================================

INPUT_PATH = "data/processed/ICRISAR/icrisat_cleaned"

OUTPUT_PATH = "data/processed/ICRISAR/district_features"

DISTRICT_KEY = ["State Code", "Dist Code"]

YIELD_COLUMNS = [
    "RICE YIELD (Kg per ha)",
    "PEARL MILLET YIELD (Kg per ha)",
    "GROUNDNUT YIELD (Kg per ha)",
    "CHICKPEA YIELD (Kg per ha)",
    "SUGARCANE YIELD (Kg per ha)"
]

# ==========================================
# SPARK SESSION
# ==========================================

spark = (
    SparkSession.builder
    .appName("ICRISAT Feature Engineering")
    .master("local[*]")
    .config("spark.driver.memory", "4g")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

print("\n========== ICRISAT FEATURE ENGINEERING ==========\n")

# ==========================================
# 1. LOAD CLEANED DATA
# ==========================================

df = spark.read.parquet(INPUT_PATH)

print("Input Rows:", df.count())
print("Input Columns:", len(df.columns))

# Validate required columns
required_columns = DISTRICT_KEY + ["Year"] + YIELD_COLUMNS

missing_columns = [
    c for c in required_columns if c not in df.columns
]

if missing_columns:
    raise ValueError(f"Missing columns: {missing_columns}")

# ==========================================
# 2. CONVERT CROP COLUMNS INTO LONG FORMAT
# ==========================================

# One observation per district, year and crop.

crop_array = array(*[
    struct(
        lit(crop.replace(" YIELD (Kg per ha)", "")).alias("Crop"),
        col(crop).cast(DoubleType()).alias("Yield")
    )
    for crop in YIELD_COLUMNS
])

long_df = (
    df.select(
        *DISTRICT_KEY,
        col("State Name"),
        col("Dist Name"),
        col("Year").cast(DoubleType()).alias("Year"),
        explode(crop_array).alias("CropData")
    )
    .select(
        *DISTRICT_KEY,
        "State Name",
        "Dist Name",
        "Year",
        col("CropData.Crop").alias("Crop"),
        col("CropData.Yield").alias("Yield")
    )
    .filter(
        col("Yield").isNotNull() &
        col("Year").isNotNull()
    )
)

print("\n========== LONG FORMAT ==========")

print("Total Crop Observations:", long_df.count())

long_df.show(10, truncate=False)

# ==========================================
# 3. GROUP BY DISTRICT AND CROP
# ==========================================

group_columns = DISTRICT_KEY + [
    "State Name",
    "Dist Name",
    "Crop"
]

stats = (
    long_df
    .groupBy(*group_columns)
    .agg(
        count("*").alias("Observation_Count"),

        avg("Yield").alias("Mean_Yield"),

        stddev_samp("Yield").alias("Yield_Std"),

        stddev_samp("Year").alias("Year_Std"),

        corr("Yield", "Year").alias("Yield_Year_Correlation"),

        spark_min("Yield").alias("Minimum_Yield")
    )
)

print("\n========== AGGREGATED STATISTICS ==========")

stats.show(10, truncate=False)

# ==========================================
# 4. CALCULATE TREND SLOPE
# ==========================================

stats = stats.withColumn(
    "Trend_Slope",
    col("Yield_Year_Correlation") *
    col("Yield_Std") /
    col("Year_Std")
)

# ==========================================
# 5. CALCULATE DETRENDED STANDARD DEVIATION
# ==========================================

stats = stats.withColumn(
    "Detrended_Std",
    col("Yield_Std") *
    sqrt(
        greatest(
            lit(0.0),
            lit(1.0) -
            col("Yield_Year_Correlation") ** 2
        )
    )
)

# ==========================================
# 6. CALCULATE DETRENDED CV
# ==========================================

stats = stats.withColumn(
    "Detrended_CV",
    col("Detrended_Std") / col("Mean_Yield")
)

# ==========================================
# 7. CALCULATE WORST YEAR DROP
# ==========================================

stats = stats.withColumn(
    "Worst_Year_Drop",
    (col("Mean_Yield") - col("Minimum_Yield")) /
    col("Mean_Yield")
)

# ==========================================
# 8. HANDLE INVALID FEATURES
# ==========================================

feature_columns = [
    "Mean_Yield",
    "Trend_Slope",
    "Detrended_CV",
    "Worst_Year_Drop"
]

# A valid feature record requires:
# - At least 2 observations
# - Non-zero mean yield
# - Non-zero year and yield standard deviation
# - Valid correlation

stats = stats.filter(
    (col("Observation_Count") >= 18) &
    (col("Mean_Yield") > 0) &
    (col("Yield_Std").isNotNull()) &
    (col("Year_Std") > 0) &
    (col("Yield_Year_Correlation").isNotNull())
)

# Remove records with invalid numerical features
valid_condition = reduce(
    lambda a, b: a & b,
    [
        col(c).isNotNull() & ~isnan(col(c))
        for c in feature_columns
    ]
)

stats = stats.filter(valid_condition)

# Remove infinity values
for feature in feature_columns:

    stats = stats.filter(
        spark_abs(col(feature)) < lit(float("inf"))
    )

# ==========================================
# 9. FINAL FEATURE DATASET
# ==========================================

final_features = stats.select(
    *DISTRICT_KEY,
    "State Name",
    "Dist Name",
    "Crop",
    "Observation_Count",
    "Mean_Yield",
    "Trend_Slope",
    "Detrended_CV",
    "Worst_Year_Drop"
)

print("\n========== FINAL FEATURE DATASET ==========")

print("Total District-Crop Records:", final_features.count())

final_features.show(20, truncate=False)

# ==========================================
# 10. FEATURE VALIDATION
# ==========================================

print("\n========== NULL VALUE CHECK ==========")

for feature in feature_columns:

    null_count = final_features.filter(
        col(feature).isNull() | isnan(col(feature))
    ).count()

    print(f"{feature}: {null_count} invalid values")

print("\n========== FEATURE DISTRIBUTIONS ==========")

final_features.select(
    *feature_columns
).describe().show(truncate=False)

# Percentile analysis
for feature in feature_columns:

    print(f"\nDistribution: {feature}")

    print(
        final_features.approxQuantile(
            feature,
            [0.0, 0.25, 0.50, 0.75, 0.95, 1.0],
            0.01
        )
    )

# ==========================================
# 11. SAVE FEATURE DATASET
# ==========================================

final_features.write \
    .mode("overwrite") \
    .parquet(OUTPUT_PATH)

print("\n========== EXPORT COMPLETED ==========")

print("Output:", OUTPUT_PATH)

print("\nFEATURE ENGINEERING COMPLETED SUCCESSFULLY!")

spark.stop()