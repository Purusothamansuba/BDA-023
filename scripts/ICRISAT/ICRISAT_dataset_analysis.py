import pandas as pd
import numpy as np

# Load dataset
data = pd.read_csv("data/raw/ICRISAT/ICRISAT.csv")

# Clean column names and text fields
data.columns = data.columns.str.strip()

for col in ["State Name", "Dist Name"]:
    data[col] = data[col].astype("string").str.strip()

print("\n========== DATASET OVERVIEW ==========")

# 1. Number of rows and columns
print("Total Rows:", data.shape[0])
print("Total Columns:", data.shape[1])

print("\nColumn Names:")
print(data.columns.tolist())

# 2. Number of districts, states and years
print("\n========== GEOGRAPHICAL AND TEMPORAL COVERAGE ==========")

print("Total Districts:", data["Dist Code"].nunique())
print("Total States:", data["State Name"].nunique())
print("Total Years:", data["Year"].nunique())

print("Year Range:",
      data["Year"].min(), "to", data["Year"].max())

print("\nAvailable States:")
print(sorted(data["State Name"].dropna().unique()))

# 3. Year coverage for each district
print("\n========== DISTRICT YEAR COVERAGE ==========")

district_coverage = (
    data.groupby(["State Name", "Dist Name"])
    .agg(
        Start_Year=("Year", "min"),
        End_Year=("Year", "max"),
        Available_Years=("Year", "nunique")
    )
    .reset_index()
)

district_coverage["Expected_Years"] = (
    district_coverage["End_Year"]
    - district_coverage["Start_Year"] + 1
)

district_coverage["Missing_Years"] = (
    district_coverage["Expected_Years"]
    - district_coverage["Available_Years"]
)

print(district_coverage.to_string(index=False))

# Save district coverage
district_coverage.to_csv(
    "data/district_year_coverage.csv", index=False
)

# 4. Districts with very few years
print("\n========== DISTRICTS WITH FEW YEARS ==========")

print("Districts with less than 10 years:")

print(
    district_coverage[
        district_coverage["Available_Years"] < 10
    ].to_string(index=False)
)

# 5. Duplicate records
print("\n========== DUPLICATE RECORDS ==========")

duplicates = data.duplicated(
    subset=["Dist Code", "Year"]
).sum()

print("Duplicate District-Year Records:", duplicates)

# 6. Missing data analysis
print("\n========== MISSING DATA ANALYSIS ==========")

# Actual blank / NaN values
missing = data.isnull().sum()

print("Total Missing Cells:", missing.sum())

print("\nColumns with missing values:")
print(missing[missing > 0].sort_values(ascending=False))

# ICRISAT uses -1 as a missing-data indicator
numeric_data = data.select_dtypes(include=np.number)

negative_one = (numeric_data == -1).sum()

print("\nColumns containing -1:")
print(negative_one[negative_one > 0].sort_values(ascending=False))

print("\nTotal -1 values:", negative_one.sum())

# 7. Zero-value analysis
print("\n========== ZERO VALUE ANALYSIS ==========")

zero_values = (numeric_data == 0).sum()

print("Total Zero Values:", zero_values.sum())

print("\nColumns with most zero values:")
print(zero_values[zero_values > 0].sort_values(
    ascending=False
).head(30))

# 8. Negative values other than -1
print("\n========== OTHER NEGATIVE VALUES ==========")

other_negative = (
    (numeric_data < 0) & (numeric_data != -1)
).sum()

print(other_negative[other_negative > 0])

# 9. Crop yield analysis
print("\n========== CROP YIELD ANALYSIS ==========")

yield_columns = [
    col for col in data.columns
    if "YIELD" in col.upper()
]

for col in yield_columns:

    values = pd.to_numeric(data[col], errors="coerce")

    # Exclude missing values and -1 placeholders
    valid = values[(values != -1) & values.notna()]

    if valid.empty:
        continue

    print(f"\n{col}")

    print("Valid Records:", len(valid))
    print("Minimum:", valid.min())
    print("Maximum:", valid.max())
    print("Mean:", round(valid.mean(), 2))
    print("Median:", round(valid.median(), 2))
    print("Standard Deviation:", round(valid.std(), 2))

    print("Zero Yield Records:", (valid == 0).sum())

    # IQR-based outlier detection
    Q1 = valid.quantile(0.25)
    Q3 = valid.quantile(0.75)

    IQR = Q3 - Q1

    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR

    outliers = valid[(valid < lower) | (valid > upper)]

    print("Potential Outliers:", len(outliers))
    print("Upper Outlier Threshold:", round(upper, 2))

# 10. Extremely high numerical values
print("\n========== EXTREME NUMERICAL VALUES ==========")

for col in yield_columns:

    values = pd.to_numeric(data[col], errors="coerce")

    valid = values[(values != -1) & values.notna()]

    if valid.empty:
        continue

    threshold = valid.quantile(0.99)

    extreme = data.loc[
        valid[valid > threshold].index,
        ["State Name", "Dist Name", "Year", col]
    ]

    print(f"\nTop 1% extreme values in {col}:")
    print(extreme.sort_values(
        by=col, ascending=False
    ).head(10).to_string(index=False))

# 11. Statistical summary
print("\n========== STATISTICAL SUMMARY ==========")

print(data.describe().T.to_string())

print("\n========== EDA COMPLETED ==========")