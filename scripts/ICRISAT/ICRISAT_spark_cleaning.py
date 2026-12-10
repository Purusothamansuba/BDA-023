from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    when,
    countDistinct,
    count,
    sum as spark_sum
)

import os

# ==========================================
# CONFIGURATION
# ==========================================

INPUT_PATH = "data/raw/ICRISAT.csv"

OUTPUT_PATH = "data/processed/icrisat_cleaned"
LOOKUP_PATH = "data/processed/district_lookup"
COVERAGE_PATH = "data/processed/district_coverage"

MIN_YEARS = 20

# ==========================================
# SPARK SESSION
# ==========================================

spark = (
    SparkSession.builder
    .appName("ICRISAT Data Cleaning")
    .master("local[*]")
    .config("spark.driver.memory", "4g")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

print("\n========== ICRISAT SPARK CLEANING ==========\n")

# ==========================================
# 1. LOAD DATA
# ==========================================

df = (
    spark.read
    .option("header", True)
    .option("inferSchema", True)
    .option("mode", "PERMISSIVE")
    .csv(INPUT_PATH)
)

df = df.toDF(*[c.strip() for c in df.columns])

print("========== RAW DATA ==========")

print("Rows:", df.count())
print("Columns:", len(df.columns))

df.printSchema()

# ==========================================
# 2. IDENTIFY IMPORTANT COLUMNS
# ==========================================

district_key = ["State Code", "Dist Code"]

metadata_columns = [
    "State Code",
    "Dist Code",
    "State Name",
    "Dist Name",
    "Year"
]

yield_columns = [
    c for c in df.columns
    if "YIELD" in c.upper()
]

print("\nYield Columns:")
print(yield_columns)

if not yield_columns:
    raise ValueError("No crop yield columns found.")

# ==========================================
# 3. HANDLE MISSING VALUES
# ==========================================

# Convert -1 to NULL in numeric data columns.
# Do not modify district codes, state codes or years.

numeric_columns = [
    field.name
    for field in df.schema.fields
    if field.dataType.typeName() in (
        "integer", "long", "float", "double", "short"
    )
]

data_columns = [
    c for c in numeric_columns
    if c not in district_key + ["Year"]
]

for c in data_columns:

    df = df.withColumn(
        c,
        when(col(c) == -1, None).otherwise(col(c))
    )

print("\n========== MISSING VALUE HANDLING ==========")

for c in yield_columns:

    missing = df.filter(col(c).isNull()).count()

    print(f"{c}: {missing} missing values")

# ==========================================
# 4. REMOVE ROWS WITHOUT VALID YIELD
# ==========================================

valid_yield_condition = None

for c in yield_columns:

    condition = col(c).isNotNull()

    if valid_yield_condition is None:
        valid_yield_condition = condition
    else:
        valid_yield_condition = (
            valid_yield_condition | condition
        )

raw_rows = df.count()

df = df.filter(valid_yield_condition)

print("\n========== VALID YIELD FILTER ==========")

print("Original Rows:", raw_rows)
print("Rows with at least one valid yield:", df.count())
print("Removed Rows:", raw_rows - df.count())

# ==========================================
# 5. DISTRICT YEAR COVERAGE
# ==========================================

district_coverage = (
    df.groupBy(*district_key)
    .agg(
        countDistinct("Year").alias("Available_Years")
    )
)

print("\n========== DISTRICT COVERAGE ==========")

print("Total Districts:", district_coverage.count())

# ==========================================
# 6. FILTER DISTRICTS BY MINIMUM YEARS
# ==========================================

eligible_districts = (
    district_coverage
    .filter(col("Available_Years") >= MIN_YEARS)
)

ineligible_districts = (
    district_coverage
    .filter(col("Available_Years") < MIN_YEARS)
)

total_districts = district_coverage.count()
eligible_count = eligible_districts.count()
dropped_count = ineligible_districts.count()

print("\n========== DISTRICT FILTERING ==========")

print("Minimum Required Years:", MIN_YEARS)
print("Original Districts:", total_districts)
print("Eligible Districts:", eligible_count)
print("Dropped Districts:", dropped_count)

print("\nDropped District Details:")

ineligible_districts.orderBy(
    "Available_Years"
).show(100, truncate=False)

# ==========================================
# 7. FILTER MAIN DATASET
# ==========================================

cleaned_df = df.join(
    eligible_districts.select(*district_key),
    on=district_key,
    how="inner"
)

print("\n========== CLEANED DATASET ==========")

print("Rows:", cleaned_df.count())

print(
    "Districts:",
    cleaned_df.select(*district_key).distinct().count()
)

# ==========================================
# 8. CREATE DISTRICT LOOKUP TABLE
# ==========================================

district_lookup = (
    cleaned_df
    .select(
        "State Code",
        "Dist Code",
        "State Name",
        "Dist Name"
    )
    .dropDuplicates(district_key)
)

print("\n========== DISTRICT LOOKUP ==========")

print("Lookup Records:", district_lookup.count())

district_lookup.show(10, truncate=False)

# ==========================================
# 9. CREATE FINAL COVERAGE TABLE
# ==========================================

final_coverage = (
    eligible_districts
    .join(
        district_lookup.select(*district_key),
        on=district_key,
        how="inner"
    )
)

# ==========================================
# 10. SAVE PROCESSED DATA
# ==========================================

cleaned_df.write \
    .mode("overwrite") \
    .parquet(OUTPUT_PATH)

district_lookup.write \
    .mode("overwrite") \
    .parquet(LOOKUP_PATH)

final_coverage.write \
    .mode("overwrite") \
    .parquet(COVERAGE_PATH)

print("\n========== EXPORT COMPLETED ==========")

print("Cleaned Dataset:", OUTPUT_PATH)
print("District Lookup:", LOOKUP_PATH)
print("District Coverage:", COVERAGE_PATH)

print("\nICRISAT CLEANING COMPLETED SUCCESSFULLY!")

spark.stop()