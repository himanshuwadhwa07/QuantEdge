
import pandas as pd
import numpy as np
from pathlib import Path

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

audit_log = []

print("\n" + "=" * 60)
print("QUANTEDGE - DATA CLEANING AND VALIDATION")
print("=" * 60)


# Record every cleaning operation
def log_operation(dataset, operation, affected, action):

    audit_log.append({
        "dataset": dataset,
        "operation": operation,
        "affected_records": int(affected),
        "action": action
    })


# Standardise column names
def standardise_columns(df):

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    return df


# ==========================================
# 1. MARKET DATA CLEANING
# ==========================================

market = pd.read_csv(RAW_DIR / "market_data.csv")

market_before = len(market)
market_missing_before = market.isna().sum().sum()

market = standardise_columns(market)

market["date"] = pd.to_datetime(
    market["date"],
    errors="coerce"
)

market["ticker"] = (
    market["ticker"]
    .astype("string")
    .str.strip()
    .str.upper()
)

market["sector"] = (
    market["sector"]
    .astype("string")
    .str.strip()
)

numeric_columns = [
    "open", "high", "low",
    "close", "adj_close", "volume"
]

for column in numeric_columns:

    market[column] = pd.to_numeric(
        market[column],
        errors="coerce"
    )

market[numeric_columns] = market[
    numeric_columns
].replace([np.inf, -np.inf], np.nan)

# Remove exact duplicate rows
duplicates = market.duplicated().sum()

market = market.drop_duplicates()

log_operation(
    "Market",
    "Exact duplicate detection",
    duplicates,
    "Removed exact duplicates"
)

# Identify invalid records
price_columns = [
    "open", "high", "low",
    "close", "adj_close"
]

invalid_prices = (
    market[price_columns] <= 0
).any(axis=1)

invalid_volume = market["volume"] < 0

invalid_ohlc = (
    (market["high"] < market["low"])
    | (market["high"] < market["open"])
    | (market["high"] < market["close"])
    | (market["low"] > market["open"])
    | (market["low"] > market["close"])
)

missing_required = market[
    ["date", "ticker", "sector"] + numeric_columns
].isna().any(axis=1)

invalid_keys = (
    market["ticker"].eq("").fillna(True)
    | market["sector"].eq("").fillna(True)
)

conflicting_keys = market.duplicated(
    subset=["date", "ticker"],
    keep=False
)

invalid_mask = (
    invalid_prices
    | invalid_volume
    | invalid_ohlc
    | missing_required
    | invalid_keys
    | conflicting_keys
)

# Preserve rejected records for investigation
rejected_market = market.loc[
    invalid_mask
].copy()

rejected_market.to_csv(
    REPORT_DIR / "rejected_market_records.csv",
    index=False
)

log_operation(
    "Market",
    "Financial validation",
    invalid_mask.sum(),
    "Quarantined invalid records"
)

market = market.loc[
    ~invalid_mask
].copy()

market = market.sort_values(
    ["ticker", "date"]
).reset_index(drop=True)

# Preliminary daily returns
market["daily_return"] = (
    market.groupby("ticker")["adj_close"]
    .pct_change(fill_method=None)
)

# Return outlier detection
mean_return = market.groupby("ticker")[
    "daily_return"
].transform("mean")

std_return = market.groupby("ticker")[
    "daily_return"
].transform("std")

market["return_zscore"] = (
    (market["daily_return"] - mean_return)
    / std_return.replace(0, np.nan)
)

market["is_return_outlier"] = (
    market["return_zscore"].abs() > 3
)

outlier_count = market[
    "is_return_outlier"
].sum()

log_operation(
    "Market",
    "Statistical outlier detection",
    outlier_count,
    "Flagged and retained"
)

# Check trading-date coverage against SPY
benchmark_dates = set(
    market.loc[
        market["ticker"] == "SPY", "date"
    ]
)

coverage_records = []

for ticker, group in market.groupby("ticker"):

    asset_dates = set(group["date"])

    missing_dates = benchmark_dates - asset_dates
    extra_dates = asset_dates - benchmark_dates

    coverage_records.append({
        "ticker": ticker,
        "observed_dates": len(asset_dates),
        "benchmark_dates": len(benchmark_dates),
        "missing_trading_dates": len(missing_dates),
        "extra_trading_dates": len(extra_dates)
    })

coverage = pd.DataFrame(coverage_records)

coverage.to_csv(
    REPORT_DIR / "trading_date_coverage.csv",
    index=False
)

market.to_csv(
    PROCESSED_DIR / "cleaned_market_data.csv",
    index=False
)


# ==========================================
# 2. MACROECONOMIC DATA CLEANING
# ==========================================

macro = pd.read_csv(RAW_DIR / "macro_data.csv")

macro_before = len(macro)
macro_missing_before = macro.isna().sum().sum()

macro = standardise_columns(macro)

macro["date"] = pd.to_datetime(
    macro["date"],
    errors="coerce"
)

macro["value"] = pd.to_numeric(
    macro["value"],
    errors="coerce"
)

macro["value"] = macro["value"].replace(
    [np.inf, -np.inf],
    np.nan
)

macro["series_id"] = (
    macro["series_id"]
    .astype("string")
    .str.strip()
    .str.upper()
)

macro_duplicates = macro.duplicated().sum()

macro = macro.drop_duplicates()

log_operation(
    "Macro",
    "Exact duplicate detection",
    macro_duplicates,
    "Removed exact duplicates"
)

# Validate required metadata and unique keys
invalid_macro = (
    macro[
        [
            "date", "series_id", "indicator",
            "frequency", "unit", "source"
        ]
    ].isna().any(axis=1)
    | macro["series_id"].eq("").fillna(True)
    | macro.duplicated(
        subset=["date", "series_id"],
        keep=False
    )
)

macro.loc[invalid_macro].to_csv(
    REPORT_DIR / "rejected_macro_records.csv",
    index=False
)

log_operation(
    "Macro",
    "Metadata and key validation",
    invalid_macro.sum(),
    "Quarantined invalid records"
)

macro = macro.loc[~invalid_macro].copy()

macro = macro.sort_values(
    ["series_id", "date"]
).reset_index(drop=True)

# Preserve original missing observations
macro["is_missing_original"] = (
    macro["value"].isna()
)

macro["data_status"] = np.where(
    macro["value"].isna(),
    "Missing",
    "Observed"
)

missing_macro = macro["value"].isna().sum()

log_operation(
    "Macro",
    "Missing value assessment",
    missing_macro,
    "Preserved and flagged; no imputation"
)

macro.to_csv(
    PROCESSED_DIR / "cleaned_macro_data.csv",
    index=False
)

# Observed-only dataset for descriptive analysis
macro_observed = macro.dropna(
    subset=["value"]
)

macro_observed.to_csv(
    PROCESSED_DIR / "macro_observed_data.csv",
    index=False
)

# Missing observation report
macro.loc[
    macro["is_missing_original"]
].to_csv(
    REPORT_DIR / "macro_missing_observations.csv",
    index=False
)


# ==========================================
# 3. BEFORE AND AFTER QUALITY REPORT
# ==========================================

quality_comparison = pd.DataFrame({
    "metric": [
        "Market records",
        "Macro records",
        "Market missing original fields",
        "Macro missing original fields",
        "Market duplicate keys",
        "Macro duplicate keys"
    ],

    "before_cleaning": [
        market_before,
        macro_before,
        market_missing_before,
        macro_missing_before,
        duplicates + conflicting_keys.sum(),
        macro_duplicates
    ],

    "after_cleaning": [
        len(market),
        len(macro),
        market[
            [
                "date", "ticker", "sector",
                "open", "high", "low",
                "close", "adj_close", "volume"
            ]
        ].isna().sum().sum(),
        macro[
            [
                "date", "series_id", "indicator",
                "value", "frequency", "unit",
                "source"
            ]
        ].isna().sum().sum(),
        market.duplicated(
            subset=["date", "ticker"]
        ).sum(),
        macro.duplicated(
            subset=["date", "series_id"]
        ).sum()
    ]
})

# Use actual raw duplicate-key counts
raw_market = pd.read_csv(
    RAW_DIR / "market_data.csv"
)

raw_macro = pd.read_csv(
    RAW_DIR / "macro_data.csv"
)

quality_comparison.loc[
    quality_comparison["metric"] ==
    "Market duplicate keys",
    "before_cleaning"
] = raw_market.duplicated(
    subset=["Date", "Ticker"]
).sum()

quality_comparison.loc[
    quality_comparison["metric"] ==
    "Macro duplicate keys",
    "before_cleaning"
] = raw_macro.duplicated(
    subset=["Date", "Series_ID"]
).sum()

quality_comparison.to_csv(
    REPORT_DIR / "quality_comparison.csv",
    index=False
)

audit_df = pd.DataFrame(audit_log)

audit_df.to_csv(
    REPORT_DIR / "cleaning_audit_log.csv",
    index=False
)


# ==========================================
# 4. FINAL VALIDATION
# ==========================================

assert not market.duplicated(
    subset=["date", "ticker"]
).any(), "Market duplicate keys found"

assert not macro.duplicated(
    subset=["date", "series_id"]
).any(), "Macro duplicate keys found"

assert (
    market[price_columns] > 0
).all().all(), "Invalid market prices found"

assert (
    market["volume"] >= 0
).all(), "Invalid volume found"

assert market["adj_close"].notna().all(), (
    "Missing adjusted prices found"
)

print("\nBEFORE AND AFTER COMPARISON")

print(
    quality_comparison.to_string(index=False)
)

print("\nCLEANING AUDIT LOG")

print(audit_df.to_string(index=False))

print("\nTRADING DATE COVERAGE")

print(coverage.to_string(index=False))

print("\n" + "=" * 60)
print("DATA CLEANING COMPLETED")
print("=" * 60)

print(f"Cleaned market records: {len(market):,}")
print(f"Cleaned macro records: {len(macro):,}")
print(f"Observed macro records: {len(macro_observed):,}")
print(f"Return outliers retained: {outlier_count}")
print(f"Macro missing values flagged: {missing_macro}")
print(f"Market records quarantined: {len(rejected_market)}")
print(f"Processed files saved to: {PROCESSED_DIR}")
print("All final validation checks passed.")
