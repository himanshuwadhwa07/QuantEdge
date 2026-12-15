
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"
FIGURE_DIR = REPORT_DIR / "figures"

FIGURE_DIR.mkdir(parents=True, exist_ok=True)

# Financial assumptions
TRADING_DAYS = 252
RISK_FREE_RATE = 0.04
CONFIDENCE_LEVEL = 0.95
BENCHMARK = "SPY"

DAILY_RF = RISK_FREE_RATE / TRADING_DAYS

sns.set_theme(style="whitegrid")

print("\n" + "=" * 60)
print("QUANTEDGE - QUANTITATIVE FINANCIAL ANALYSIS")
print("=" * 60)

# Load validated market data
market = pd.read_csv(
    PROCESSED_DIR / "cleaned_market_data.csv"
)

market["date"] = pd.to_datetime(market["date"])

market = market.sort_values(
    ["ticker", "date"]
).reset_index(drop=True)

# Create price matrix
prices = market.pivot(
    index="date",
    columns="ticker",
    values="adj_close"
).sort_index()

# Calculate daily returns
returns = prices.pct_change(
    fill_method=None
).replace([np.inf, -np.inf], np.nan)

benchmark_returns = returns[BENCHMARK]

metrics = []


# Safe division
def safe_divide(numerator, denominator):

    if pd.isna(denominator) or denominator == 0:
        return np.nan

    return numerator / denominator


# ==========================================
# 1. ASSET LEVEL FINANCIAL METRICS
# ==========================================

for ticker in prices.columns:

    asset_prices = prices[ticker].dropna()
    asset_returns = returns[ticker].dropna()

    sector = market.loc[
        market["ticker"] == ticker,
        "sector"
    ].iloc[0]

    # Total return
    total_return = (
        asset_prices.iloc[-1]
        / asset_prices.iloc[0] - 1
    )

    # Compound annual growth rate
    years = (
        asset_prices.index[-1]
        - asset_prices.index[0]
    ).days / 365.25

    cagr = (
        (1 + total_return) ** (1 / years) - 1
        if years > 0 else np.nan
    )

    # Annualised arithmetic return
    annual_return = (
        asset_returns.mean() * TRADING_DAYS
    )

    # Annualised volatility
    annual_volatility = (
        asset_returns.std()
        * np.sqrt(TRADING_DAYS)
    )

    # Sharpe ratio
    sharpe = safe_divide(
        annual_return - RISK_FREE_RATE,
        annual_volatility
    )

    # Sortino ratio
    downside = np.minimum(
        asset_returns - DAILY_RF,
        0
    )

    downside_deviation = (
        np.sqrt(np.mean(downside ** 2))
        * np.sqrt(TRADING_DAYS)
    )

    sortino = safe_divide(
        annual_return - RISK_FREE_RATE,
        downside_deviation
    )

    # Maximum drawdown
    running_peak = asset_prices.cummax()

    drawdown = (
        asset_prices / running_peak - 1
    )

    max_drawdown = drawdown.min()

    # Align asset and benchmark returns
    aligned = pd.concat(
        [
            asset_returns.rename("asset"),
            benchmark_returns.rename("benchmark")
        ],
        axis=1,
        sort=False
    ).dropna()

    # Beta
    beta = safe_divide(
        aligned["asset"].cov(
            aligned["benchmark"]
        ),
        aligned["benchmark"].var()
    )

    # Jensen's Alpha
    aligned_asset_return = (
        aligned["asset"].mean() * TRADING_DAYS
    )

    aligned_benchmark_return = (
        aligned["benchmark"].mean()
        * TRADING_DAYS
    )

    alpha = (
        aligned_asset_return
        - RISK_FREE_RATE
        - beta * (
            aligned_benchmark_return
            - RISK_FREE_RATE
        )
    )

    # Historical Value at Risk
    var_threshold = asset_returns.quantile(
        1 - CONFIDENCE_LEVEL
    )

    var_95 = -var_threshold

    # Historical Conditional VaR
    cvar_95 = -asset_returns[
        asset_returns <= var_threshold
    ].mean()

    # Additional statistics
    win_rate = (asset_returns > 0).mean()

    skewness = asset_returns.skew()

    kurtosis = asset_returns.kurt()

    calmar_ratio = safe_divide(
        cagr,
        abs(max_drawdown)
    )

    metrics.append({
        "ticker": ticker,
        "sector": sector,
        "observations": len(asset_returns),
        "start_date": asset_prices.index[0],
        "end_date": asset_prices.index[-1],
        "total_return": total_return,
        "cagr": cagr,
        "annual_return": annual_return,
        "annual_volatility": annual_volatility,
        "sharpe_ratio": sharpe,
        "sortino_ratio": sortino,
        "max_drawdown": max_drawdown,
        "beta": beta,
        "alpha": alpha,
        "var_95_daily": var_95,
        "cvar_95_daily": cvar_95,
        "win_rate": win_rate,
        "skewness": skewness,
        "excess_kurtosis": kurtosis,
        "calmar_ratio": calmar_ratio
    })

    print(f"Financial metrics calculated: {ticker}")


metrics_df = pd.DataFrame(metrics)

metrics_df = metrics_df.sort_values(
    "sharpe_ratio",
    ascending=False
).reset_index(drop=True)

metrics_df["sharpe_rank"] = (
    metrics_df["sharpe_ratio"]
    .rank(ascending=False, method="min")
)

metrics_df.to_csv(
    PROCESSED_DIR / "asset_financial_metrics.csv",
    index=False
)


# ==========================================
# 2. DAILY FINANCIAL ANALYTICS
# ==========================================

daily_data = []

for ticker in prices.columns:

    price = prices[ticker]
    daily_return = returns[ticker]

    asset_df = pd.DataFrame({
        "date": prices.index,
        "ticker": ticker,
        "adj_close": price.values,
        "daily_return": daily_return.values,
        "cumulative_return": (
            price / price.dropna().iloc[0] - 1
        ).values,
        "drawdown": (
            price / price.cummax() - 1
        ).values,
        "rolling_30d_volatility": (
            daily_return.rolling(30).std()
            * np.sqrt(TRADING_DAYS)
        ).values,
        "rolling_90d_volatility": (
            daily_return.rolling(90).std()
            * np.sqrt(TRADING_DAYS)
        ).values,
        "moving_average_50d": (
            price.rolling(50).mean()
        ).values,
        "moving_average_200d": (
            price.rolling(200).mean()
        ).values
    })

    daily_data.append(asset_df)

daily_analytics = pd.concat(
    daily_data,
    ignore_index=True
)

daily_analytics.to_csv(
    PROCESSED_DIR / "daily_financial_analytics.csv",
    index=False
)


# ==========================================
# 3. ANNUAL PERFORMANCE
# ==========================================

annual_returns = (
    (1 + returns)
    .groupby(returns.index.year)
    .prod(min_count=1) - 1
)

annual_returns.index.name = "year"

annual_returns.to_csv(
    REPORT_DIR / "annual_asset_returns.csv"
)


# ==========================================
# 4. RISK AND CORRELATION MATRICES
# ==========================================

returns.corr().to_csv(
    PROCESSED_DIR / "asset_correlation_matrix.csv"
)

(
    returns.cov() * TRADING_DAYS
).to_csv(
    PROCESSED_DIR / "annual_covariance_matrix.csv"
)


# ==========================================
# 5. ANALYTICAL VISUALISATIONS
# ==========================================

# Chart 1: Risk-return scatter plot
plt.figure(figsize=(13, 8))

sns.scatterplot(
    data=metrics_df,
    x="annual_volatility",
    y="cagr",
    hue="sector",
    s=120
)

for _, row in metrics_df.iterrows():

    plt.annotate(
        row["ticker"],
        (
            row["annual_volatility"],
            row["cagr"]
        ),
        xytext=(5, 5),
        textcoords="offset points",
        fontsize=9
    )

plt.title("Asset Risk-Return Analysis")
plt.xlabel("Annualised Volatility")
plt.ylabel("Compound Annual Growth Rate")

plt.gca().xaxis.set_major_formatter(
    plt.matplotlib.ticker.PercentFormatter(1)
)

plt.gca().yaxis.set_major_formatter(
    plt.matplotlib.ticker.PercentFormatter(1)
)

plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "05_risk_return_analysis.png",
    dpi=300
)

plt.close()


# Chart 2: Sharpe ratio ranking
plt.figure(figsize=(12, 8))

sns.barplot(
    data=metrics_df,
    x="sharpe_ratio",
    y="ticker",
    color="steelblue"
)

plt.title("Risk-Adjusted Performance - Sharpe Ratio")
plt.xlabel("Sharpe Ratio")
plt.ylabel("Financial Asset")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "06_sharpe_ratio_ranking.png",
    dpi=300
)

plt.close()


# Chart 3: Maximum drawdown
drawdown_df = metrics_df.sort_values(
    "max_drawdown"
).copy()

drawdown_df["drawdown_percent"] = (
    drawdown_df["max_drawdown"] * 100
)

plt.figure(figsize=(12, 8))

sns.barplot(
    data=drawdown_df,
    x="drawdown_percent",
    y="ticker",
    color="indianred"
)

plt.title("Historical Maximum Drawdown")
plt.xlabel("Maximum Drawdown (%)")
plt.ylabel("Financial Asset")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "07_maximum_drawdown.png",
    dpi=300
)

plt.close()


# Chart 4: VaR vs Conditional VaR
risk_df = metrics_df.set_index("ticker")[
    ["var_95_daily", "cvar_95_daily"]
] * 100

risk_df.columns = ["VaR 95%", "CVaR 95%"]

risk_df.plot(
    kind="bar",
    figsize=(15, 7)
)

plt.title("Daily Downside Risk - VaR vs CVaR")
plt.xlabel("Financial Asset")
plt.ylabel("Estimated Loss (%)")
plt.xticks(rotation=45)
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "08_var_cvar_comparison.png",
    dpi=300
)

plt.close()


# Chart 5: Rolling volatility
plt.figure(figsize=(14, 7))

selected_assets = [
    "AAPL", "NVDA", "SPY",
    "GLD", "TLT", "AIG"
]

for ticker in selected_assets:

    if ticker not in returns.columns:
        continue

    rolling_volatility = (
        returns[ticker].rolling(30).std()
        * np.sqrt(TRADING_DAYS)
        * 100
    )

    plt.plot(
        rolling_volatility.index,
        rolling_volatility,
        label=ticker
    )

plt.title("30-Trading-Day Rolling Annualised Volatility")
plt.xlabel("Date")
plt.ylabel("Annualised Volatility (%)")
plt.legend()
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "09_rolling_volatility.png",
    dpi=300
)

plt.close()


# Chart 6: Annual returns heatmap
plt.figure(figsize=(16, 7))

sns.heatmap(
    annual_returns.T * 100,
    annot=True,
    fmt=".1f",
    cmap="RdYlGn",
    center=0
)

plt.title("Annual Asset Performance (%)")
plt.xlabel("Year")
plt.ylabel("Financial Asset")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "10_annual_returns_heatmap.png",
    dpi=300
)

plt.close()


# ==========================================
# 6. VALIDATION CHECKS
# ==========================================

assert metrics_df["ticker"].is_unique

assert (
    metrics_df["annual_volatility"] >= 0
).all()

assert (
    metrics_df["max_drawdown"] <= 0
).all()

assert (
    metrics_df["cvar_95_daily"]
    >= metrics_df["var_95_daily"] - 1e-10
).all()

spy_metrics = metrics_df.loc[
    metrics_df["ticker"] == BENCHMARK
].iloc[0]

assert np.isclose(
    spy_metrics["beta"], 1
)

assert np.isclose(
    spy_metrics["alpha"], 0
)


# ==========================================
# 7. FINAL SUMMARY
# ==========================================

display_df = metrics_df[
    [
        "ticker",
        "cagr",
        "annual_volatility",
        "sharpe_ratio",
        "sortino_ratio",
        "max_drawdown",
        "beta",
        "var_95_daily"
    ]
].copy()

percentage_columns = [
    "cagr",
    "annual_volatility",
    "max_drawdown",
    "var_95_daily"
]

for column in percentage_columns:

    display_df[column] = (
        display_df[column] * 100
    ).map(lambda x: f"{x:.2f}%")

print("\nASSET FINANCIAL METRICS")

print(
    display_df.round(3).to_string(index=False)
)

print("\n" + "=" * 60)
print("QUANTITATIVE ANALYSIS COMPLETED")
print("=" * 60)

print(f"Assets analysed: {len(metrics_df)}")
print(f"Daily analytical records: {len(daily_analytics):,}")
print(f"Benchmark: {BENCHMARK}")
print(f"Assumed risk-free rate: {RISK_FREE_RATE:.2%}")

print(
    "Highest historical CAGR:",
    metrics_df.loc[
        metrics_df["cagr"].idxmax(), "ticker"
    ]
)

print(
    "Highest historical Sharpe ratio:",
    metrics_df.loc[
        metrics_df["sharpe_ratio"].idxmax(), "ticker"
    ]
)

print(
    "Lowest historical volatility:",
    metrics_df.loc[
        metrics_df["annual_volatility"].idxmin(),
        "ticker"
    ]
)

print("All financial validation checks passed.")
print(f"Processed files saved to: {PROCESSED_DIR}")
print(f"Charts saved to: {FIGURE_DIR}")
