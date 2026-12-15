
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

# Model assumptions
INITIAL_CAPITAL = 100000
TRADING_DAYS = 252
RISK_FREE_RATE = 0.04
TRANSACTION_COST = 0.001
TEST_START = "2024-01-01"

sns.set_theme(style="whitegrid")

print("\n" + "=" * 60)
print("QUANTEDGE - BACKTESTING AND STRESS TESTING")
print("=" * 60)

# Load datasets
market = pd.read_csv(
    PROCESSED_DIR / "cleaned_market_data.csv"
)

weights_df = pd.read_csv(
    PROCESSED_DIR / "portfolio_weights.csv"
)

market["date"] = pd.to_datetime(market["date"])

prices = market.pivot(
    index="date",
    columns="ticker",
    values="adj_close"
).sort_index()

returns = prices.pct_change(
    fill_method=None
).dropna()

test = returns.loc[TEST_START:].copy()

assets = returns.columns.tolist()

allocation = weights_df.pivot(
    index="portfolio",
    columns="ticker",
    values="weight"
).reindex(columns=assets)

sectors = market.drop_duplicates(
    "ticker"
).set_index("ticker")["sector"].to_dict()

assert not test.empty
assert allocation.notna().all().all()

assert np.allclose(
    allocation.sum(axis=1), 1
)


# ==========================================
# 1. REALISTIC PORTFOLIO BACKTEST
# ==========================================

def backtest(data, target_weights, cost_rate):

    holdings = (
        INITIAL_CAPITAL
        * target_weights.copy()
    )

    previous_month = None
    previous_value = INITIAL_CAPITAL

    records = []

    for date, row in data.iterrows():

        current_month = (
            date.year, date.month
        )

        trading_cost = 0.0
        turnover = 0.0

        # Rebalance before the first daily
        # return of each new month
        if (
            previous_month is not None
            and current_month != previous_month
        ):

            current_value = holdings.sum()

            current_weights = (
                holdings / current_value
            )

            traded_fraction = np.abs(
                target_weights
                - current_weights
            ).sum()

            turnover = traded_fraction / 2

            trading_cost = (
                current_value
                * traded_fraction
                * cost_rate
            )

            holdings = (
                current_value - trading_cost
            ) * target_weights

        # Apply daily asset returns
        holdings = holdings * (
            1 + row.to_numpy()
        )

        portfolio_value = holdings.sum()

        daily_return = (
            portfolio_value
            / previous_value - 1
        )

        records.append({
            "date": date,
            "portfolio_value": portfolio_value,
            "daily_return": daily_return,
            "transaction_cost": trading_cost,
            "turnover": turnover
        })

        previous_value = portfolio_value
        previous_month = current_month

    result = pd.DataFrame(records)

    result["cumulative_return"] = (
        result["portfolio_value"]
        / INITIAL_CAPITAL - 1
    )

    peak = result[
        "portfolio_value"
    ].cummax().clip(lower=INITIAL_CAPITAL)

    result["drawdown"] = (
        result["portfolio_value"] / peak - 1
    )

    return result


# ==========================================
# 2. PERFORMANCE METRICS
# ==========================================

def calculate_metrics(result):

    r = result["daily_return"]

    final_value = result[
        "portfolio_value"
    ].iloc[-1]

    total_return = (
        final_value / INITIAL_CAPITAL - 1
    )

    cagr = (
        (1 + total_return)
        ** (TRADING_DAYS / len(r))
        - 1
    )

    annual_return = (
        r.mean() * TRADING_DAYS
    )

    volatility = (
        r.std() * np.sqrt(TRADING_DAYS)
    )

    sharpe = (
        (annual_return - RISK_FREE_RATE)
        / volatility
        if volatility > 0 else np.nan
    )

    threshold = r.quantile(0.05)

    return {
        "final_value": final_value,
        "total_return": total_return,
        "cagr": cagr,
        "annual_return": annual_return,
        "annual_volatility": volatility,
        "sharpe_ratio": sharpe,
        "max_drawdown":
            result["drawdown"].min(),
        "var_95_daily": -threshold,
        "cvar_95_daily":
            -r[r <= threshold].mean(),
        "total_transaction_cost":
            result["transaction_cost"].sum(),
        "total_turnover":
            result["turnover"].sum()
    }


# ==========================================
# 3. RUN MONTHLY BACKTESTS
# ==========================================

all_daily = []
all_metrics = []

for name, row in allocation.iterrows():

    weights = row.to_numpy()

    result = backtest(
        test,
        weights,
        TRANSACTION_COST
    )

    gross_result = backtest(
        test,
        weights,
        0
    )

    result["portfolio"] = name

    result["rolling_90d_sharpe"] = (
        (
            result["daily_return"]
            .rolling(90).mean()
            * TRADING_DAYS
            - RISK_FREE_RATE
        )
        /
        (
            result["daily_return"]
            .rolling(90).std()
            * np.sqrt(TRADING_DAYS)
        )
    )

    metrics = calculate_metrics(result)

    metrics["portfolio"] = name

    metrics["final_value_without_costs"] = (
        gross_result["portfolio_value"].iloc[-1]
    )

    metrics["transaction_cost_impact"] = (
        metrics["final_value_without_costs"]
        - metrics["final_value"]
    )

    all_metrics.append(metrics)
    all_daily.append(result)

    print("Backtest completed:", name)

daily_df = pd.concat(
    all_daily,
    ignore_index=True
)

metrics_df = pd.DataFrame(all_metrics)


# ==========================================
# 4. BENCHMARK RELATIVE ANALYSIS
# ==========================================

daily_matrix = daily_df.pivot(
    index="date",
    columns="portfolio",
    values="daily_return"
)

benchmark = daily_matrix["SPY Benchmark"]

relative_metrics = []

for name in daily_matrix.columns:

    active_return = (
        daily_matrix[name] - benchmark
    )

    tracking_error = (
        active_return.std()
        * np.sqrt(TRADING_DAYS)
    )

    annual_active_return = (
        active_return.mean()
        * TRADING_DAYS
    )

    information_ratio = (
        annual_active_return / tracking_error
        if tracking_error > 1e-12
        else np.nan
    )

    relative_metrics.append({
        "portfolio": name,
        "annual_active_return":
            annual_active_return,
        "tracking_error":
            tracking_error,
        "information_ratio":
            information_ratio
    })

relative_df = pd.DataFrame(
    relative_metrics
)

metrics_df = metrics_df.merge(
    relative_df,
    on="portfolio"
)

metrics_df.to_csv(
    PROCESSED_DIR / "backtest_metrics.csv",
    index=False
)

daily_df.to_csv(
    PROCESSED_DIR / "backtest_daily.csv",
    index=False
)


# ==========================================
# 5. HISTORICAL STRESS TESTING
# ==========================================

historical_scenarios = {
    "COVID-19 Crash": (
        "2020-02-20",
        "2020-03-23"
    ),
    "2022 Market Downturn": (
        "2022-01-01",
        "2022-12-31"
    )
}

historical_records = []

for scenario, dates in historical_scenarios.items():

    scenario_data = returns.loc[
        dates[0]:dates[1]
    ]

    assert not scenario_data.empty

    for name, row in allocation.iterrows():

        result = backtest(
            scenario_data,
            row.to_numpy(),
            TRANSACTION_COST
        )

        metrics = calculate_metrics(result)

        historical_records.append({
            "scenario": scenario,
            "portfolio": name,
            "start_date":
                scenario_data.index.min(),
            "end_date":
                scenario_data.index.max(),
            "scenario_return":
                metrics["total_return"],
            "max_drawdown":
                metrics["max_drawdown"],
            "final_value":
                metrics["final_value"],
            "hypothetical_loss_usd":
                INITIAL_CAPITAL
                - metrics["final_value"]
        })

historical_df = pd.DataFrame(
    historical_records
)

historical_df.to_csv(
    PROCESSED_DIR / "historical_stress_tests.csv",
    index=False
)


# ==========================================
# 6. HYPOTHETICAL STRESS TESTING
# ==========================================

# Illustrative instantaneous asset shocks
# These are assumptions, not forecasts.

scenario_shocks = {
    "Technology Crash": {
        "Technology": -0.30,
        "Banking": -0.10,
        "Insurance": -0.08,
        "Healthcare": -0.05,
        "Energy": -0.05,
        "ETF": -0.10
    },

    "Financial Sector Crisis": {
        "Technology": -0.15,
        "Banking": -0.35,
        "Insurance": -0.25,
        "Healthcare": -0.08,
        "Energy": -0.10,
        "ETF": -0.15
    },

    "Broad Market Recession": {
        "Technology": -0.25,
        "Banking": -0.30,
        "Insurance": -0.20,
        "Healthcare": -0.12,
        "Energy": -0.25,
        "ETF": -0.20
    },

    "Interest Rate Shock": {
        "Technology": -0.20,
        "Banking": -0.10,
        "Insurance": -0.08,
        "Healthcare": -0.07,
        "Energy": -0.05,
        "ETF": -0.12
    }
}

# Separate shocks for individual ETFs
etf_overrides = {
    "Technology Crash": {
        "QQQ": -0.25,
        "SPY": -0.15,
        "VTI": -0.15,
        "GLD": 0.05,
        "TLT": 0.04
    },

    "Financial Sector Crisis": {
        "QQQ": -0.15,
        "SPY": -0.20,
        "VTI": -0.20,
        "GLD": 0.08,
        "TLT": 0.06
    },

    "Broad Market Recession": {
        "QQQ": -0.25,
        "SPY": -0.22,
        "VTI": -0.22,
        "GLD": 0.07,
        "TLT": 0.08
    },

    "Interest Rate Shock": {
        "QQQ": -0.20,
        "SPY": -0.12,
        "VTI": -0.12,
        "GLD": -0.08,
        "TLT": -0.18
    }
}

stress_records = []
shock_records = []

for scenario, shocks in scenario_shocks.items():

    asset_shocks = []

    for ticker in assets:

        sector = sectors[ticker]

        shock = etf_overrides[
            scenario
        ].get(
            ticker,
            shocks[sector]
        )

        asset_shocks.append(shock)

        shock_records.append({
            "scenario": scenario,
            "ticker": ticker,
            "sector": sector,
            "assumed_shock": shock
        })

    asset_shocks = np.array(asset_shocks)

    for name, row in allocation.iterrows():

        portfolio_impact = float(
            row.to_numpy() @ asset_shocks
        )

        stress_records.append({
            "scenario": scenario,
            "portfolio": name,
            "portfolio_impact":
                portfolio_impact,
            "profit_loss_usd":
                INITIAL_CAPITAL
                * portfolio_impact,
            "stressed_value":
                INITIAL_CAPITAL
                * (1 + portfolio_impact)
        })

stress_df = pd.DataFrame(stress_records)

stress_df.to_csv(
    PROCESSED_DIR / "hypothetical_stress_tests.csv",
    index=False
)

pd.DataFrame(shock_records).to_csv(
    REPORT_DIR / "stress_scenario_assumptions.csv",
    index=False
)


# ==========================================
# 7. VISUALISATIONS
# ==========================================

# Chart 1: Net portfolio performance
plt.figure(figsize=(14, 7))

for name, group in daily_df.groupby("portfolio"):

    plt.plot(
        group["date"],
        group["portfolio_value"],
        label=name
    )

plt.title("Monthly Rebalanced Portfolio Performance")
plt.xlabel("Date")
plt.ylabel("Portfolio Value After Costs (USD)")
plt.legend()
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "16_realistic_backtest.png",
    dpi=300
)

plt.close()


# Chart 2: Historical stress testing
historical_matrix = historical_df.pivot(
    index="portfolio",
    columns="scenario",
    values="scenario_return"
) * 100

plt.figure(figsize=(11, 7))

sns.heatmap(
    historical_matrix,
    annot=True,
    fmt=".2f",
    cmap="RdYlGn",
    center=0
)

plt.title("Historical Stress Test Returns (%)")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "17_historical_stress_tests.png",
    dpi=300
)

plt.close()


# Chart 3: Hypothetical stress testing
stress_matrix = stress_df.pivot(
    index="portfolio",
    columns="scenario",
    values="portfolio_impact"
) * 100

plt.figure(figsize=(13, 7))

sns.heatmap(
    stress_matrix,
    annot=True,
    fmt=".2f",
    cmap="RdYlGn",
    center=0
)

plt.title("Hypothetical Portfolio Stress Impact (%)")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "18_hypothetical_stress_tests.png",
    dpi=300
)

plt.close()


# Chart 4: Transaction costs
plt.figure(figsize=(11, 6))

sns.barplot(
    data=metrics_df,
    x="total_transaction_cost",
    y="portfolio",
    color="steelblue"
)

plt.title("Portfolio Transaction Costs")
plt.xlabel("Total Transaction Costs (USD)")
plt.ylabel("Portfolio")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "19_transaction_costs.png",
    dpi=300
)

plt.close()


# Chart 5: Rolling Sharpe ratios
plt.figure(figsize=(14, 7))

for name, group in daily_df.groupby("portfolio"):

    plt.plot(
        group["date"],
        group["rolling_90d_sharpe"],
        label=name
    )

plt.axhline(
    0,
    color="black",
    linestyle="--",
    alpha=0.5
)

plt.title("90-Trading-Day Rolling Sharpe Ratio")
plt.xlabel("Date")
plt.ylabel("Sharpe Ratio")
plt.legend()
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "20_rolling_sharpe.png",
    dpi=300
)

plt.close()


# ==========================================
# 8. VALIDATION
# ==========================================

assert (
    metrics_df["total_transaction_cost"] >= 0
).all()

assert (
    metrics_df["transaction_cost_impact"] >= -1e-6
).all()

assert (
    metrics_df["max_drawdown"] <= 0
).all()

assert (
    daily_df["portfolio_value"] > 0
).all()

assert (
    metrics_df["cvar_95_daily"]
    >= metrics_df["var_95_daily"] - 1e-10
).all()

assert len(stress_df) == (
    len(allocation) * len(scenario_shocks)
)

assert len(daily_df) == (
    len(test) * len(allocation)
)

spy = metrics_df.loc[
    metrics_df["portfolio"] == "SPY Benchmark"
].iloc[0]

assert np.isclose(
    spy["tracking_error"], 0
)

assert np.isclose(
    spy["total_transaction_cost"], 0
)

expected_spy_value = (
    INITIAL_CAPITAL
    * (1 + test["SPY"]).prod()
)

assert np.isclose(
    spy["final_value"],
    expected_spy_value
)


# ==========================================
# 9. FINAL SUMMARY
# ==========================================

print("\nMONTHLY BACKTEST RESULTS")

summary = metrics_df[[
    "portfolio",
    "final_value",
    "cagr",
    "annual_volatility",
    "sharpe_ratio",
    "max_drawdown",
    "total_transaction_cost",
    "information_ratio"
]].copy()

for column in [
    "cagr",
    "annual_volatility",
    "max_drawdown"
]:

    summary[column] = (
        summary[column] * 100
    ).map(lambda x: f"{x:.2f}%")

print(
    summary.round(3).to_string(index=False)
)

print("\nHISTORICAL STRESS TEST RETURNS (%)")

print(
    historical_matrix.round(2).to_string()
)

print("\nHYPOTHETICAL STRESS IMPACT (%)")

print(
    stress_matrix.round(2).to_string()
)

print("\n" + "=" * 60)
print("BACKTESTING AND STRESS TESTING COMPLETED")
print("=" * 60)

print("Portfolios tested:", len(allocation))
print("Historical scenarios:", len(historical_scenarios))
print("Hypothetical scenarios:", len(scenario_shocks))
print("Daily backtest records:", len(daily_df))
print("Transaction cost rate:", TRANSACTION_COST)
print("All backtesting validation checks passed.")
print("Processed files:", PROCESSED_DIR)
print("Charts:", FIGURE_DIR)
