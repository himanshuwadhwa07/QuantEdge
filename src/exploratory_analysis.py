
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"
FIGURE_DIR = REPORT_DIR / "figures"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")

# Load datasets
market = pd.read_csv(RAW_DIR / "market_data.csv")
macro = pd.read_csv(RAW_DIR / "macro_data.csv")

market["Date"] = pd.to_datetime(market["Date"])
macro["Date"] = pd.to_datetime(macro["Date"])

market = market.sort_values(["Ticker", "Date"])

# Dataset overview
print("\n" + "=" * 60)
print("QUANTEDGE - EXPLORATORY DATA ANALYSIS")
print("=" * 60)

print("\nMARKET DATA OVERVIEW")
print("Rows:", market.shape[0])
print("Columns:", market.shape[1])
print("Assets:", market["Ticker"].nunique())

print("\nFirst five records:")
print(market.head())

print("\nMarket data types:")
print(market.dtypes)

print("\nMACROECONOMIC DATA OVERVIEW")
print("Rows:", macro.shape[0])
print("Columns:", macro.shape[1])
print("Indicators:", macro["Series_ID"].nunique())

print("\nMacroeconomic data types:")
print(macro.dtypes)

# Missing value analysis
print("\nMARKET DATA - MISSING VALUES")
print(market.isnull().sum())

print("\nMACRO DATA - MISSING VALUES")
print(macro.isnull().sum())

# Duplicate analysis
market_duplicates = market.duplicated(
    subset=["Date", "Ticker"]
).sum()

macro_duplicates = macro.duplicated(
    subset=["Date", "Series_ID"]
).sum()

print("\nDUPLICATE RECORDS")
print("Market duplicates:", market_duplicates)
print("Macro duplicates:", macro_duplicates)

# Descriptive statistics
print("\nMARKET DESCRIPTIVE STATISTICS")
print(market.describe())

market.describe().to_csv(
    REPORT_DIR / "market_statistics.csv"
)

# Asset completeness
asset_summary = market.groupby("Ticker").agg(
    Sector=("Sector", "first"),
    Records=("Date", "size"),
    Valid_Prices=("Adj Close", "count"),
    Start_Date=("Date", "min"),
    End_Date=("Date", "max"),
    Average_Price=("Adj Close", "mean"),
    Average_Volume=("Volume", "mean")
).reset_index()

asset_summary["Completeness_Percent"] = (
    asset_summary["Valid_Prices"]
    / asset_summary["Records"] * 100
)

asset_summary.to_csv(
    REPORT_DIR / "asset_summary.csv",
    index=False
)

print("\nASSET SUMMARY")
print(asset_summary.to_string(index=False))

# Macroeconomic indicator summary
macro_summary = macro.groupby("Series_ID").agg(
    Indicator=("Indicator", "first"),
    Frequency=("Frequency", "first"),
    Records=("Date", "size"),
    Valid_Values=("Value", "count"),
    Start_Date=("Date", "min"),
    End_Date=("Date", "max")
).reset_index()

macro_summary["Missing_Values"] = (
    macro_summary["Records"]
    - macro_summary["Valid_Values"]
)

macro_summary.to_csv(
    REPORT_DIR / "macro_summary.csv",
    index=False
)

print("\nMACROECONOMIC SUMMARY")
print(macro_summary.to_string(index=False))

# Financial data validation
price_columns = [
    "Open", "High", "Low", "Close", "Adj Close"
]

invalid_prices = (
    market[price_columns] <= 0
).any(axis=1).sum()

invalid_volume = (market["Volume"] < 0).sum()

invalid_ohlc = (
    (market["High"] < market["Low"])
    | (market["High"] < market["Open"])
    | (market["High"] < market["Close"])
    | (market["Low"] > market["Open"])
    | (market["Low"] > market["Close"])
).sum()

print("\nFINANCIAL VALIDATION")
print("Invalid prices:", invalid_prices)
print("Invalid volume:", invalid_volume)
print("Invalid OHLC records:", invalid_ohlc)

# Preliminary daily returns
market["Daily_Return"] = (
    market.groupby("Ticker")["Adj Close"]
    .pct_change(fill_method=None)
)

market["Daily_Return"] = market[
    "Daily_Return"
].replace([np.inf, -np.inf], np.nan)

# Statistical outlier detection
mean_returns = market.groupby("Ticker")[
    "Daily_Return"
].transform("mean")

std_returns = market.groupby("Ticker")[
    "Daily_Return"
].transform("std")

market["Return_ZScore"] = (
    (market["Daily_Return"] - mean_returns)
    / std_returns.replace(0, np.nan)
)

outliers = market[
    market["Return_ZScore"].abs() > 3
]

outliers.to_csv(
    REPORT_DIR / "return_outliers.csv",
    index=False
)

print("\nOUTLIER ANALYSIS")
print("Unusual return observations:", len(outliers))

# Data quality report
quality_report = pd.DataFrame({
    "Metric": [
        "Market records",
        "Macro records",
        "Market assets",
        "Macro indicators",
        "Market missing cells",
        "Macro missing cells",
        "Market duplicate keys",
        "Macro duplicate keys",
        "Invalid price records",
        "Invalid volume records",
        "Invalid OHLC records",
        "Return outliers"
    ],
    "Value": [
        len(market),
        len(macro),
        market["Ticker"].nunique(),
        macro["Series_ID"].nunique(),
        market.drop(
            columns=["Daily_Return", "Return_ZScore"]
        ).isnull().sum().sum(),
        macro.isnull().sum().sum(),
        market_duplicates,
        macro_duplicates,
        invalid_prices,
        invalid_volume,
        invalid_ohlc,
        len(outliers)
    ]
})

quality_report.to_csv(
    REPORT_DIR / "data_quality_report.csv",
    index=False
)

# Chart 1: Records per asset
plt.figure(figsize=(13, 6))

sns.barplot(
    data=asset_summary,
    x="Ticker",
    y="Records",
    color="steelblue"
)

plt.title("Data Availability Across Financial Assets")
plt.xlabel("Asset")
plt.ylabel("Number of Observations")
plt.xticks(rotation=45)
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "01_asset_availability.png",
    dpi=300
)

plt.close()

# Chart 2: Normalised price performance
prices = market.pivot_table(
    index="Date",
    columns="Ticker",
    values="Adj Close"
)

base_prices = prices.apply(
    lambda col: (
        col.dropna().iloc[0]
        if col.notna().any()
        else np.nan
    )
)

normalised_prices = prices.div(base_prices) * 100

selected_assets = [
    "AAPL", "MSFT", "NVDA",
    "SPY", "GLD", "TLT"
]

selected_assets = [
    asset for asset in selected_assets
    if asset in normalised_prices.columns
]

plt.figure(figsize=(13, 7))

for ticker in selected_assets:
    plt.plot(
        normalised_prices.index,
        normalised_prices[ticker],
        label=ticker
    )

plt.title("Normalised Historical Asset Performance")
plt.xlabel("Date")
plt.ylabel("Normalised Value (Base = 100)")
plt.legend()
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "02_asset_performance.png",
    dpi=300
)

plt.close()

# Chart 3: Daily return distribution
plt.figure(figsize=(12, 6))

sns.histplot(
    market["Daily_Return"].dropna() * 100,
    bins=100,
    kde=True,
    color="steelblue"
)

plt.title("Distribution of Daily Financial Returns")
plt.xlabel("Daily Return (%)")
plt.ylabel("Frequency")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "03_return_distribution.png",
    dpi=300
)

plt.close()

# Chart 4: Correlation matrix
returns = prices.pct_change(fill_method=None)

correlation = returns.corr()

correlation.to_csv(
    REPORT_DIR / "correlation_matrix.csv"
)

plt.figure(figsize=(15, 12))

sns.heatmap(
    correlation,
    annot=True,
    fmt=".2f",
    cmap="coolwarm",
    center=0,
    vmin=-1,
    vmax=1
)

plt.title("Financial Asset Return Correlation Matrix")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "04_correlation_matrix.png",
    dpi=300
)

plt.close()

# Chart 5: Macroeconomic trends
for series_id in macro["Series_ID"].unique():

    subset = macro[
        macro["Series_ID"] == series_id
    ].sort_values("Date")

    indicator = subset["Indicator"].iloc[0]
    unit = subset["Unit"].iloc[0]

    plt.figure(figsize=(12, 5))

    plt.plot(
        subset["Date"],
        subset["Value"],
        color="steelblue"
    )

    plt.title(indicator + " - Historical Trend")
    plt.xlabel("Date")
    plt.ylabel(unit)
    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / f"macro_{series_id}.png",
        dpi=300
    )

    plt.close()

# Final summary
print("\n" + "=" * 60)
print("DATA QUALITY REPORT")
print("=" * 60)

print(quality_report.to_string(index=False))

print("\nEDA COMPLETED SUCCESSFULLY")
print(f"Reports saved to: {REPORT_DIR}")
print(f"Charts saved to: {FIGURE_DIR}")
