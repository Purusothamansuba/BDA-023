# ==========================================
# ICRISAT CROP SEASON CONFIGURATION
# ==========================================

START_YEAR = 1990
END_YEAR = 2015

MIN_DISTRICT_YEARS = 20
MIN_CROP_YEARS = 18
MIN_CROP_AREA_1000_HA = 0.05  # 50 ha minimum to avoid micro-plot yield noise
MIN_SEASON_COVERAGE_PCT = 0.95  # 95% of expected days in season (drops incomplete Rabi 2015/1989)
EXPECTED_SEASON_DAYS = {"kharif": 122, "rabi": 182, "summer": 61}

CROP_SEASONS = {

    "RICE": {
        "season": "KHARIF",
        "start_month": 6,
        "end_month": 9,
        "crosses_year": False
    },

    "PEARL MILLET": {
        "season": "KHARIF",
        "start_month": 6,
        "end_month": 9,
        "crosses_year": False
    },

    "GROUNDNUT": {
        "season": "KHARIF",
        "start_month": 6,
        "end_month": 9,
        "crosses_year": False
    },

    "CHICKPEA": {
        "season": "RABI",
        "start_month": 10,
        "end_month": 3,
        "crosses_year": True
    },

    "SUGARCANE": {
        "season": "ANNUAL",
        "start_month": 1,
        "end_month": 12,
        "crosses_year": False
    }
}

# Single source of truth for month -> season mapping used by IMD and NASA POWER
MONTH_TO_SEASON = {
    1: "rabi",
    2: "rabi",
    3: "rabi",
    4: "summer",
    5: "summer",
    6: "kharif",
    7: "kharif",
    8: "kharif",
    9: "kharif",
    10: "rabi",
    11: "rabi",
    12: "rabi",
}

FINAL_K_BY_CROP = {
    "RICE": 4,
    "GROUNDNUT": 3,
    "CHICKPEA": 4,
    "PEARL MILLET": 4,
    "SUGARCANE": 2,
}

# ==========================================
# CLIMATE DATA SOURCES
# ==========================================

CLIMATE_SOURCES = {

    "IMD": {
        "role": "PRIMARY_RAINFALL",
        "variable": "RAINFALL",
        "unit": "mm"
    },

    "NASA_POWER": {
        "role": "TEMPERATURE_AND_SOLAR",
        "parameters": [
            "T2M",
            "T2M_MAX",
            "T2M_MIN",
            "ALLSKY_SFC_SW_DWN"
        ]
    },

    "NASA_RAINFALL": {
        "role": "RAINFALL_CROSS_VALIDATION",
        "parameter": "PRECTOTCORR"
    }
}