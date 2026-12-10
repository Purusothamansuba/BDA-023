import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

# ==========================================
# CONFIGURATION
# ==========================================

DATA_PATH = "data/raw/ICRISAT.csv"
COVERAGE_PATH = "data/processed/district_year_coverage.csv"
OUTPUT_DIR = "visualization/plots"

os.makedirs(OUTPUT_DIR, exist_ok=True)

plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.3

# ==========================================
# LOAD DATA
# ==========================================

data = pd.read_csv(DATA_PATH)

data.columns = data.columns.str.strip()

# Convert missing-data placeholder to NaN
data.replace(-1, np.nan, inplace=True)

data["Year"] = pd.to_numeric(data["Year"], errors="coerce")

yield_columns = [
    col for col in data.columns
    if "YIELD" in col.upper()
]

print("Dataset loaded successfully")
print("Rows:", data.shape[0])
print("Columns:", data.shape[1])
print("Yield columns:", len(yield_columns))


# ==========================================
# 1. DISTRICT AND STATE DISTRIBUTION
# ==========================================

districts_per_state = (
    data.groupby("State Name")["Dist Code"]
    .nunique()
    .sort_values(ascending=False)
)

plt.figure(figsize=(14, 7))

districts_per_state.plot(kind="bar")

plt.title("Number of Districts Across States")
plt.xlabel("State")
plt.ylabel("Number of Districts")
plt.xticks(rotation=90)

plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/districts_per_state.png", dpi=300)
plt.close()


# ==========================================
# 2. YEARLY DATA AVAILABILITY
# ==========================================

year_counts = data.groupby("Year").size()

plt.figure(figsize=(14, 6))

plt.plot(
    year_counts.index,
    year_counts.values,
    marker="o",
    linewidth=2
)

plt.title("Number of District Records Per Year")
plt.xlabel("Year")
plt.ylabel("Number of Records")

plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/yearly_records.png", dpi=300)
plt.close()


# ==========================================
# 3. DISTRICT YEAR COVERAGE
# ==========================================

coverage = pd.read_csv(COVERAGE_PATH)

plt.figure(figsize=(12, 6))

plt.hist(
    coverage["Available_Years"],
    bins=20,
    edgecolor="black"
)

plt.title("Distribution of Available Years Per District")
plt.xlabel("Number of Available Years")
plt.ylabel("Number of Districts")

plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/district_year_coverage.png", dpi=300)
plt.close()


# ==========================================
# 4. MISSING DATA DISTRIBUTION
# ==========================================

missing_counts = data.isnull().sum()

missing_counts = (
    missing_counts[missing_counts > 0]
    .sort_values(ascending=False)
    .head(25)
)

plt.figure(figsize=(14, 7))

missing_counts.plot(kind="bar")

plt.title("Top 25 Columns With Missing Values")
plt.xlabel("Columns")
plt.ylabel("Missing Values")
plt.xticks(rotation=90)

plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/missing_values.png", dpi=300)
plt.close()


# ==========================================
# 5. ZERO VALUE DISTRIBUTION
# ==========================================

numeric_data = data.select_dtypes(include=np.number)

zero_counts = (numeric_data == 0).sum()

zero_counts = (
    zero_counts[zero_counts > 0]
    .sort_values(ascending=False)
    .head(25)
)

plt.figure(figsize=(14, 7))

zero_counts.plot(kind="bar")

plt.title("Top 25 Columns Containing Zero Values")
plt.xlabel("Columns")
plt.ylabel("Number of Zero Values")
plt.xticks(rotation=90)

plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/zero_values.png", dpi=300)
plt.close()


# ==========================================
# 6. CROP YIELD DISTRIBUTIONS
# ==========================================

for col in yield_columns:

    values = pd.to_numeric(data[col], errors="coerce").dropna()

    if values.empty:
        continue

    plt.figure(figsize=(10, 6))

    plt.hist(
        values,
        bins=40,
        edgecolor="black"
    )

    plt.title(f"Yield Distribution - {col}")
    plt.xlabel("Yield (Kg per ha)")
    plt.ylabel("Frequency")

    plt.tight_layout()

    filename = col.replace(" ", "_").replace("/", "_")

    plt.savefig(
        f"{OUTPUT_DIR}/yield_distribution_{filename}.png",
        dpi=300
    )

    plt.close()


# ==========================================
# 7. CROP YIELD BOXPLOTS
# ==========================================

yield_data = {}

for col in yield_columns:

    values = pd.to_numeric(data[col], errors="coerce").dropna()

    if not values.empty:
        yield_data[col] = values

if yield_data:

    plt.figure(figsize=(16, 8))

    plt.boxplot(
        list(yield_data.values()),
        tick_labels=list(yield_data.keys()),
        showfliers=True
    )

    plt.title("Crop Yield Distribution and Outliers")
    plt.xlabel("Crop")
    plt.ylabel("Yield (Kg per ha)")
    plt.xticks(rotation=90)

    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/yield_boxplots.png", dpi=300)
    plt.close()


# ==========================================
# 8. AVERAGE YIELD TREND OVER YEARS
# ==========================================

for col in yield_columns:

    temp = data[["Year", col]].copy()

    temp[col] = pd.to_numeric(temp[col], errors="coerce")

    yearly_yield = (
        temp.dropna()
        .groupby("Year")[col]
        .mean()
    )

    if yearly_yield.empty:
        continue

    plt.figure(figsize=(13, 6))

    plt.plot(
        yearly_yield.index,
        yearly_yield.values,
        marker="o",
        linewidth=2
    )

    plt.title(f"Average Crop Yield Trend - {col}")
    plt.xlabel("Year")
    plt.ylabel("Average Yield (Kg per ha)")

    plt.tight_layout()

    filename = col.replace(" ", "_").replace("/", "_")

    plt.savefig(
        f"{OUTPUT_DIR}/yield_trend_{filename}.png",
        dpi=300
    )

    plt.close()


# ==========================================
# 9. DISTRICT-LEVEL YIELD VARIABILITY
# ==========================================

# Select the first available crop yield column
if yield_columns:

    selected_crop = yield_columns[0]

    district_yield = data[
        ["Dist Name", selected_crop]
    ].copy()

    district_yield[selected_crop] = pd.to_numeric(
        district_yield[selected_crop],
        errors="coerce"
    )

    district_stats = (
        district_yield.dropna()
        .groupby("Dist Name")[selected_crop]
        .agg(["mean", "std"])
        .dropna()
    )

    district_stats = district_stats.sort_values(
        "std", ascending=False
    ).head(20)

    plt.figure(figsize=(14, 7))

    plt.bar(
        district_stats.index,
        district_stats["std"]
    )

    plt.title(f"Top 20 Districts by Yield Variability - {selected_crop}")
    plt.xlabel("District")
    plt.ylabel("Yield Standard Deviation")
    plt.xticks(rotation=90)

    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/district_yield_variability.png", dpi=300)
    plt.close()


# ==========================================
# 10. CORRELATION HEATMAP
# ==========================================

if len(yield_columns) > 1:

    correlation = data[yield_columns].corr()

    fig, ax = plt.subplots(figsize=(12, 10))

    image = ax.imshow(
        correlation,
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
        aspect="auto"
    )

    ax.set_xticks(range(len(yield_columns)))
    ax.set_yticks(range(len(yield_columns)))

    ax.set_xticklabels(yield_columns, rotation=90)
    ax.set_yticklabels(yield_columns)

    ax.set_title("Correlation Between Crop Yields")

    fig.colorbar(image, ax=ax, label="Correlation")

    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/yield_correlation.png", dpi=300)
    plt.close()


# ==========================================
# COMPLETION
# ==========================================

print("\n================================")
print("VISUALIZATION COMPLETED")
print("================================")

print("Total plots generated:", len(os.listdir(OUTPUT_DIR)))
print("Output directory:", OUTPUT_DIR)