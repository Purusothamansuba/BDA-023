# ICRISAT — Segmentation of Districts by Yield Stability Using K-Means on Apache Spark

**Project Code:** BDA-023  
**Domain:** Big Data Analytics – Agriculture  
**SDG:** SDG 2 – Zero Hunger  
**Related SDG:** SDG 13 – Climate Action  
**Technology:** Python, Pandas, NumPy, Matplotlib, Apache Spark, PySpark  
**Dataset:** ICRISAT District-Level Agricultural Dataset

---

# 1. Project Overview

Agricultural productivity is strongly influenced by climatic conditions, geographical characteristics, and environmental variations.

Farmers and agricultural planners often lack a systematic way to identify districts with stable or highly fluctuating crop yields over time.

This project aims to segment Indian agricultural districts based on crop yield stability using K-Means clustering implemented with Apache Spark.

The objective is to identify different categories of agricultural districts based on:

- Average crop productivity.
- Long-term yield trends.
- Yield instability after removing long-term trends.
- Severity of adverse yield observations.

The resulting clusters can help identify districts that exhibit consistent agricultural productivity and districts that may require additional agricultural planning and risk-management interventions.

# 2. Problem Statement

**Segmentation of Districts by Yield Stability using K-Means on Apache Spark**

Agricultural yield varies across districts and years. Comparing districts using average yield alone does not adequately represent their agricultural reliability.

For example:

- A district may have high average productivity but substantial year-to-year fluctuations.
- Another district may have moderate productivity but consistently stable yields.
- A district may show increasing productivity due to technological improvements while still experiencing climatic instability.

Therefore, this project uses statistical feature engineering and K-Means clustering to group districts according to their agricultural productivity and yield stability.

# 3. Dataset Information

## 3.1 Dataset Source

The project uses the ICRISAT District-Level Agricultural Dataset.

The dataset was obtained from:

**Dataset Title:** ICRISAT District-Level Data: Heterogeneous Climate Effect on Crop Yield and Associated Risks to Water Security in India.

**Publisher:** International Crops Research Institute for the Semi-Arid Tropics (ICRISAT).

**Published:** 11 July 2023.

**Version:** 1.

**DOI:** 10.17632/ywp3y5j9vv.1

**Dataset Description:**

The dataset contains unapportioned district-level agricultural and climate observations for India.

According to its published description, it covers:

| Attribute | Description |
|---|---|
| Districts | 560 |
| States | 20 |
| Time Period | 1990–2015 |
| Data Structure | Unbalanced panel dataset |
| Geographic Coverage | India |
| Data Categories | Agricultural production, crop area, yield, climate variables |

The dataset contains multiple agricultural and climatic variables.

## 3.2 Dataset Variables

The dataset contains geographical identifiers:

- Dist Code
- State Code
- State Name
- Dist Name
- Year

Agricultural variables include:

- Crop cultivated area.
- Crop production.
- Crop yield.

The dataset includes crop statistics for:

- Rice
- Pearl Millet
- Groundnut
- Chickpea
- Sugarcane

Climate-related variables include monthly and seasonal measurements such as:

- Temperature
- Maximum temperature
- Minimum temperature
- Rainfall
- Wind speed

These variables can support future climate-related analysis.

## 3.3 Raw Dataset Storage

Original files are stored in:

```text
data/raw/
├── ICRISAT.csv
└── ICRISAT.xls
```

The raw dataset is preserved separately from the processed datasets.

# 4. Project Architecture

The project follows a sequential data-processing architecture.

```text
                 ICRISAT DATASET
                        |
                        v
               EXPLORATORY DATA ANALYSIS
                        |
                        v
               DATASET VISUALIZATION
                        |
                        v
               APACHE SPARK CLEANING
                        |
                        v
                CLEANED DATASET
                        |
                        v
               FEATURE ENGINEERING
                        |
                        v
             FEATURE STANDARDIZATION
                        |
                        v
                K-MEANS CLUSTERING
                        |
                        v
              DISTRICT SEGMENTATION
                        |
                        v
               CLUSTER VISUALIZATION
```

The first four analytical stages have been implemented or developed.

# 5. Exploratory Data Analysis (EDA)

**Implementation:** `scripts/ICRISAT_dataset_analysis.py`

The first stage involves understanding the dataset structure, geographical coverage, temporal coverage, missing values, and agricultural observations.

## 5.1 Dataset Dimensions

The analysis examines:

- Total number of rows.
- Total number of columns.
- Available column names.
- Dataset data types.

This establishes the overall size and structure of the dataset.

## 5.2 Geographical Coverage

The following geographical statistics are calculated:

- Number of unique districts.
- Number of unique states.
- Number of geographical identifiers.
- Distribution of districts across states.

The district identifier is based on State Code and Dist Code.

## 5.3 Temporal Coverage

The dataset's year range and number of available years are examined.

For every district, the analysis calculates:

- Starting year.
- Ending year.
- Number of available years.
- Expected years within the observed range.
- Missing years within that range.

The district-year coverage results are exported to:

```text
data/processed/district_year_coverage.csv
```

This helps identify districts with incomplete historical observations.

## 5.4 Missing Data Analysis

Missing values are investigated using:

- Null-value counts.
- Negative placeholder counts.
- Zero-value counts.

The ICRISAT missing-data convention must be considered when interpreting the dataset.

The value `-1` is treated as a missing-data placeholder.

A zero is preserved because it may represent a genuine agricultural observation.

The analysis distinguishes between:

| Value | Interpretation |
|---|---|
| -1 | Missing-data placeholder |
| NULL / Blank | Missing observation |
| 0 | Potentially valid zero observation |
| Positive value | Recorded observation |

## 5.5 District Observation Coverage

Districts with insufficient historical observations are identified.

This is important because statistical measures such as standard deviation, correlation, and trend estimation require sufficient observations.

## 5.6 Duplicate Record Analysis

Duplicate district-year records are checked using:

```text
Dist Code + Year
```

The geographical identifier should also be considered alongside State Code to avoid ambiguity.

## 5.7 Crop Yield Analysis

The following statistical measures are calculated for crop yield variables:

- Minimum yield.
- Maximum yield.
- Mean yield.
- Median yield.
- Standard deviation.
- Zero-yield observations.
- Potential outliers.

The Interquartile Range (IQR) method is used to identify potential outliers.

These observations are investigated rather than automatically removed.

# 6. Dataset Visualization

**Implementation:** `scripts/ICRISAT_dataset_visualization.py`

**Library:** Matplotlib

Generated plots are stored in:

```text
visualization/ICRISAT_dataset_visualization/
```

The following visualizations have been generated.

| Visualization | Purpose |
|---|---|
| districts_per_state.png | Distribution of districts across states |
| yearly_records.png | Number of district records per year |
| district_year_coverage.png | Distribution of available years per district |
| missing_values.png | Missing observations across variables |
| zero_values.png | Zero-value distribution |
| yield_boxplots.png | Crop yield distributions and outliers |
| yield_correlation.png | Correlation between crop yields |
| yield_distribution_*.png | Individual crop yield distributions |
| yield_trend_*.png | Average crop yield trends over time |
| district_yield_variability.png | District-level yield variability |

## 6.1 Geographical Visualization

The district distribution plot provides an overview of geographical representation across states.

## 6.2 Temporal Visualization

The yearly records plot helps identify variations in the number of district observations across years.

The district-year coverage histogram highlights differences in historical data availability.

## 6.3 Missing Data Visualization

The missing-value plot identifies variables with substantial missing observations.

This supports decisions regarding data cleaning and feature selection.

## 6.4 Crop Yield Distribution

Histograms and boxplots are generated for individual crop yield variables.

These visualizations help identify:

- Distribution skewness.
- Yield variability.
- Extreme observations.
- Potential outliers.

## 6.5 Yield Trends

Yearly average yield trends are generated separately for each crop.

These plots help distinguish long-term productivity changes from short-term fluctuations.

# 7. Apache Spark Data Cleaning

**Implementation:** `scripts/ICRISAT_spark_cleaning.py`

**Framework:** Apache Spark (PySpark)

The raw dataset is processed using Apache Spark to prepare a consistent dataset for distributed analytical operations.

## 7.1 Loading the Dataset

The original CSV file is loaded into a Spark DataFrame.

```python
df = (
    spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv(INPUT_PATH)
)
```

Spark provides distributed DataFrame operations for data cleaning and aggregation.

## 7.2 District Identification

Districts are identified using a composite key:

```text
(State Code, Dist Code)
```

District names are not used as the primary identifier because names may be inconsistent or duplicated.

## 7.3 Missing Value Treatment

The missing-data placeholder `-1` is converted to NULL for numeric agricultural and climate variables.

Zero values are preserved.

Geographical codes and year identifiers are not modified by this operation.

## 7.4 Valid Yield Filtering

Rows without any valid crop yield observation are removed.

A row is retained if at least one crop yield variable contains a valid observation.

This prevents records with no usable agricultural yield information from entering the subsequent analysis.

## 7.5 District-Year Coverage

The number of distinct years containing at least one valid crop yield observation is calculated for every district.

The calculation uses:

```python
countDistinct("Year")
```

## 7.6 Minimum Observation Threshold

A minimum historical coverage threshold of 20 years is applied.

Districts with fewer than 20 distinct valid observation years are excluded.

The following statistics are recorded:

- Original district count.
- Eligible district count.
- Excluded district count.
- Observation coverage of excluded districts.

The threshold helps ensure that district-level statistical features are based on reasonably substantial historical records.

Note that this threshold applies to overall district yield availability, not necessarily to every individual crop.

## 7.7 District Lookup Table

A separate district lookup table is created.

It contains:

| Column | Description |
|---|---|
| State Code | State identifier |
| Dist Code | District identifier |
| State Name | State name |
| Dist Name | District name |

This table preserves geographical metadata separately from the analytical dataset.

## 7.8 Processed Dataset Storage

The following datasets are generated:

```text
data/processed/ICRISAR/
│
├── icrisat_cleaned/
│   ├── _SUCCESS
│   └── part-*.snappy.parquet
│
├── district_lookup/
│   ├── _SUCCESS
│   └── part-*.snappy.parquet
│
└── district_coverage/
    ├── _SUCCESS
    └── part-*.snappy.parquet
```

Parquet is used because it provides:

- Columnar storage.
- Compression.
- Efficient analytical queries.
- Schema preservation.
- Native integration with Apache Spark.

# 8. District-Level Feature Engineering

**Implementation:** `scripts/ICRISAT_feature_engineering.py`

The feature engineering stage transforms historical agricultural observations into statistical characteristics representing district-level productivity and yield stability.

Instead of directly clustering historical observations, the dataset is aggregated into district-crop feature records.

## 8.1 Crop Data Transformation

The original dataset stores crop yields in separate columns.

For analytical processing, the crop variables are transformed into a long-format representation.

Original format:

| District | Year | Rice Yield | Groundnut Yield |
|---|---|---:|---:|
| District A | 2010 | 2500 | 1200 |
| District A | 2011 | 2600 | 1300 |

Transformed format:

| District | Year | Crop | Yield |
|---|---|---|---:|
| District A | 2010 | Rice | 2500 |
| District A | 2010 | Groundnut | 1200 |
| District A | 2011 | Rice | 2600 |
| District A | 2011 | Groundnut | 1300 |

This allows each crop to be analyzed independently.

## 8.2 Feature Calculation

Four primary features are calculated for every district and crop.

### Feature 1: Mean Yield

Mean yield represents the average agricultural productivity of a district.

\[
\bar{Y} = \frac{1}{n}\sum_{i=1}^{n}Y_i
\]

Interpretation:

- Higher values indicate greater average productivity.
- Lower values indicate lower average productivity.

### Feature 2: Trend Slope

Trend slope represents the long-term direction and rate of yield change.

Instead of fitting a separate regression model for every district, the slope is calculated using correlation and standard deviations.

\[
Slope = r_{Y,t}\times\frac{\sigma_Y}{\sigma_t}
\]

Where:

- \(r_{Y,t}\) is the Pearson correlation between year and yield.
- \(\sigma_Y\) is the sample standard deviation of yield.
- \(\sigma_t\) is the sample standard deviation of year.

Interpretation:

| Trend Slope | Meaning |
|---|---|
| Positive | Yield is increasing |
| Negative | Yield is decreasing |
| Near zero | Little linear yield change |

### Feature 3: Detrended Yield CV

This is the primary yield instability feature.

Ordinary standard deviation captures both long-term trends and short-term fluctuations.

To isolate fluctuations around the linear trend, the residual standard deviation is calculated mathematically.

\[
\sigma_{residual} =
\sigma_Y\sqrt{1-r_{Y,t}^{2}}
\]

The detrended coefficient of variation is:

\[
CV_{detrended} =
\frac{\sigma_{residual}}{\bar{Y}}
\]

Interpretation:

| Detrended CV | Meaning |
|---|---|
| Low | More stable yield |
| High | More unstable yield |

This feature helps compare districts with different average productivity levels.

### Feature 4: Worst-Year Drop

This feature represents the severity of the lowest observed yield relative to the district's mean yield.

\[
WorstDrop =
\frac{\bar{Y}-Y_{min}}{\bar{Y}}
\]

Where:

- \(\bar{Y}\) is the mean yield.
- \(Y_{min}\) is the minimum observed yield.

Interpretation:

- Lower values indicate a less severe worst-year decline.
- Higher values indicate a more severe worst-year decline.

## 8.3 Distributed Aggregation

The calculations are performed using Spark DataFrame aggregation functions.

The following functions are used:

| Spark Function | Purpose |
|---|---|
| `avg()` | Mean yield |
| `stddev_samp()` | Sample standard deviation |
| `corr()` | Correlation between year and yield |
| `min()` | Minimum yield |
| `count()` | Number of observations |

All statistical calculations are grouped using:

```text
State Code
Dist Code
State Name
Dist Name
Crop
```

This avoids individual row-by-row regression for each district.

## 8.4 Invalid Feature Handling

The generated feature records are validated.

The following conditions are applied:

- At least two valid observations.
- Positive mean yield.
- Non-zero year standard deviation.
- Valid yield standard deviation.
- Valid yield-year correlation.
- No null or NaN feature values.
- No infinite feature values.

The observation count is retained to indicate the amount of historical information used to calculate each feature.

## 8.5 Feature Dataset Structure

The expected output contains:

| Column | Description |
|---|---|
| State Code | State identifier |
| Dist Code | District identifier |
| State Name | State name |
| Dist Name | District name |
| Crop | Crop identifier |
| Observation_Count | Number of valid crop observations |
| Mean_Yield | Average crop yield |
| Trend_Slope | Linear yield trend |
| Detrended_CV | Yield instability |
| Worst_Year_Drop | Relative worst-year decline |

The generated feature dataset is stored in:

```text
data/processed/ICRISAR/district_features/
```

# 9. Current Project Directory Structure

```text
BDA-023/
│
├── data/
│   ├── raw/
│   │   ├── ICRISAT.csv
│   │   └── ICRISAT.xls
│   │
│   └── processed/
│       └── ICRISAR/
│           ├── icrisat_cleaned/
│           ├── district_lookup/
│           ├── district_coverage/
│           ├── district_year_coverage.csv
│           └── district_features/
│
├── scripts/
│   ├── ICRISAT_dataset_analysis.py
│   ├── ICRISAT_dataset_visualization.py
│   ├── ICRISAT_spark_cleaning.py
│   └── ICRISAT_feature_engineering.py
│
├── src/
│
├── visualization/
│   └── ICRISAT_dataset_visualization/
│       ├── district_year_coverage.png
│       ├── district_yield_variability.png
│       ├── districts_per_state.png
│       ├── missing_values.png
│       ├── yearly_records.png
│       ├── yield_boxplots.png
│       ├── yield_correlation.png
│       ├── yield_distribution_*.png
│       ├── yield_trend_*.png
│       └── zero_values.png
│
├── reports/
│
└── documentation.md
```

# 10. Technology Stack

| Technology | Application |
|---|---|
| Python | Main programming language |
| Pandas | Initial dataset exploration |
| NumPy | Numerical operations |
| Matplotlib | Dataset visualization |
| Apache Spark | Distributed data processing |
| PySpark | Spark DataFrame API |
| Parquet | Processed dataset storage |
| K-Means | Planned district clustering |

# 11. Current Implementation Status

| Phase | Task | Status |
|---|---|---|
| 1 | Dataset acquisition | Completed |
| 2 | Exploratory Data Analysis | Completed |
| 3 | Dataset visualization | Completed |
| 4 | Spark-based data cleaning | Implemented |
| 5 | District-level feature engineering | Implemented |
| 6 | Feature validation | Implemented |
| 7 | Feature standardization | Pending |
| 8 | Optimal K selection | Pending |
| 9 | K-Means clustering | Pending |
| 10 | Cluster interpretation | Pending |
| 11 | Final visualization | Pending |
| 12 | Research evaluation and reporting | Pending |

# 12. Methodological Considerations and Limitations

## 12.1 Unbalanced Panel Dataset

The source dataset contains an unbalanced panel.

Not every district has observations for every year.

The minimum 20-year threshold reduces the impact of districts with insufficient historical coverage.

However, it does not guarantee continuous observations.

## 12.2 Historical District Boundaries

The dataset is unapportioned.

Historical district boundaries and administrative divisions may have changed.

Using State Code and Dist Code provides consistent record identification within the dataset but does not resolve historical boundary changes.

This limitation should be considered when interpreting long-term geographical comparisons.

## 12.3 Linear Detrending Assumption

The detrending calculation assumes a linear relationship between year and yield.

It removes linear trends but does not capture nonlinear technological changes or other complex temporal patterns.

## 12.4 Crop-Specific Analysis

Different crops have different yield scales and agricultural characteristics.

Therefore, clustering should be performed separately for individual crops rather than directly combining their raw yield values.

## 12.5 Statistical Reliability

Districts may have different numbers of valid observations.

Observation_Count is retained to support the interpretation of feature reliability.

## 12.6 Outliers

Extreme yield observations are not automatically removed.

They must be investigated to distinguish genuine agricultural events from data-quality issues.

# 13. Next Development Phase

The next phase is district segmentation using K-Means.

The planned process is:

1. Load the district feature dataset into Spark.
2. Select the relevant numerical features.
3. Standardize features using Spark ML StandardScaler.
4. Evaluate multiple K values.
5. Calculate Silhouette Scores.
6. Select an appropriate number of clusters.
7. Apply K-Means.
8. Assign cluster labels to districts.
9. Interpret clusters based on productivity and stability.
10. Visualize district-level cluster distributions.

The expected output is a district segmentation dataset containing geographical identifiers, crop information, calculated features, and cluster assignments.

# 14. Expected Research Outcome

The project aims to identify agricultural districts with different combinations of productivity and yield stability.

Potential interpretations include:

| District Category | Characteristics |
|---|---|
| High Productivity – Stable | High average yield and low detrended CV |
| High Productivity – Unstable | High average yield and high detrended CV |
| Low Productivity – Stable | Low average yield and low detrended CV |
| Low Productivity – Unstable | Low average yield and high detrended CV |

These categories are intended as interpretations of the resulting clusters, not predefined K-Means labels.

The final segmentation can support agricultural planning, identification of vulnerable districts, and more informed food-security decisions.

---

**Project:** BDA-023  
**Title:** Segmentation of Districts by Yield Stability using K-Means on Apache Spark  
**Current Stage:** Data Preparation and Feature Engineering  
**Next Stage:** Feature Standardization and K-Means Clustering