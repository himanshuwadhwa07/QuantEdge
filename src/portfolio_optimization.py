
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import minimize
from pathlib import Path

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"
FIGURE_DIR = REPORT_DIR / "figures"

FIGURE_DIR.mkdir(parents=True, exist_ok=True)

# Model assumptions
TRADING_DAYS = 252
RISK_FREE_RATE = 0.04
MAX_WEIGHT = 0.25
NUM_PORTFOLIOS = 10000
INITIAL_CAPITAL = 100000
TRAIN_END = "2023-12-31"
TEST_START = "2024-01-01"

rng = np.random.default_rng(42)

print("\n" + "=" * 60)
print("QUANTEDGE - PORTFOLIO OPTIMISATION")
print("=" * 60)

# Load validated market data
market = pd.read_csv(
    PROCESSED_DIR / "cleaned_market_data.csv"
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

assets = returns.columns.tolist()
n_assets = len(assets)

# Training and testing datasets
train = returns.loc[:TRAIN_END].copy()
test = returns.loc[TEST_START:].copy()

assert not train.empty
assert not test.empty
assert train.index.max() < test.index.min()

print("\nDATASET SPLIT")
print("Training observations:", len(train))
print("Testing observations:", len(test))
print("Number of assets:", n_assets)

# Estimate expected returns and covariance
# using training data only
mean_returns = (
    train.mean() * TRADING_DAYS
).to_numpy()

cov_matrix = (
    train.cov() * TRADING_DAYS
).to_numpy()

# ==========================================
# 1. PORTFOLIO MATHEMATICAL FUNCTIONS
# ==========================================

def portfolio_return(weights):

    return float(
        weights @ mean_returns
    )


def portfolio_volatility(weights):

    variance = (
        weights @ cov_matrix @ weights
    )

    return float(
        np.sqrt(max(variance, 0))
    )


def portfolio_sharpe(weights):

    volatility = portfolio_volatility(weights)

    if volatility <= 0:
        return np.nan

    return (
        portfolio_return(weights)
        - RISK_FREE_RATE
    ) / volatility


def negative_sharpe(weights):

    return -portfolio_sharpe(weights)


def portfolio_variance(weights):

    return float(
        weights @ cov_matrix @ weights
    )


# Risk contribution function
def risk_contributions(weights):

    volatility = portfolio_volatility(weights)

    if volatility <= 0:
        return np.zeros(n_assets)

    marginal_risk = (
        cov_matrix @ weights
    ) / volatility

    return weights * marginal_risk


def risk_parity_objective(weights):

    contributions = risk_contributions(weights)

    volatility = portfolio_volatility(weights)

    if volatility <= 0:
        return 1e6

    contribution_shares = (
        contributions / volatility
    )

    target = 1 / n_assets

    return np.sum(
        (contribution_shares - target) ** 2
    )


# ==========================================
# 2. OPTIMISATION CONSTRAINTS
# ==========================================

equal_weights = np.repeat(
    1 / n_assets,
    n_assets
)

bounds = tuple(
    (0, MAX_WEIGHT)
    for _ in range(n_assets)
)

constraints = [{
    "type": "eq",
    "fun": lambda w: np.sum(w) - 1
}]


def optimise(objective, extra_constraints=None):

    active_constraints = constraints.copy()

    if extra_constraints is not None:
        active_constraints.extend(
            extra_constraints
        )

    result = minimize(
        objective,
        equal_weights.copy(),
        method="SLSQP",
        bounds=bounds,
        constraints=active_constraints,
        options={
            "maxiter": 2000,
            "ftol": 1e-12
        }
    )

    if not result.success:

        raise RuntimeError(
            result.message
        )

    weights = np.clip(
        result.x,
        0,
        MAX_WEIGHT
    )

    weights = weights / weights.sum()

    assert np.isclose(weights.sum(), 1)
    assert weights.min() >= -1e-8
    assert weights.max() <= MAX_WEIGHT + 1e-7

    return weights


# ==========================================
# 3. CONSTRUCT MODEL PORTFOLIOS
# ==========================================

minimum_variance_weights = optimise(
    portfolio_variance
)

maximum_sharpe_weights = optimise(
    negative_sharpe
)

risk_parity_weights = optimise(
    risk_parity_objective
)

# Defensive allocation
defensive_allocation = {
    "GLD": 0.20,
    "TLT": 0.20,
    "JNJ": 0.15,
    "PGR": 0.15,
    "ALL": 0.10,
    "SPY": 0.10,
    "UNH": 0.05,
    "XOM": 0.05
}

assert set(defensive_allocation).issubset(assets)

defensive_weights = np.array([
    defensive_allocation.get(asset, 0)
    for asset in assets
])

benchmark_weights = np.array([
    1.0 if asset == "SPY" else 0.0
    for asset in assets
])

portfolios = {
    "Equal Weight": equal_weights,
    "Minimum Variance": minimum_variance_weights,
    "Maximum Sharpe": maximum_sharpe_weights,
    "Risk Parity": risk_parity_weights,
    "Defensive": defensive_weights,
    "SPY Benchmark": benchmark_weights
}

for name, weights in portfolios.items():

    assert np.isclose(weights.sum(), 1)
    assert weights.min() >= -1e-8

    if name != "SPY Benchmark":
        assert weights.max() <= MAX_WEIGHT + 1e-7

    print("Portfolio constructed:", name)


# ==========================================
# 4. SAVE PORTFOLIO WEIGHTS
# ==========================================

weight_records = []

for name, weights in portfolios.items():

    contributions = risk_contributions(weights)

    volatility = portfolio_volatility(weights)

    for i, ticker in enumerate(assets):

        weight_records.append({
            "portfolio": name,
            "ticker": ticker,
            "weight": weights[i],
            "initial_allocation_usd":
                weights[i] * INITIAL_CAPITAL,
            "risk_contribution": contributions[i],
            "risk_contribution_share":
                contributions[i] / volatility
        })

weights_df = pd.DataFrame(weight_records)

weights_df.to_csv(
    PROCESSED_DIR / "portfolio_weights.csv",
    index=False
)


# ==========================================
# 5. TRAINING PERFORMANCE ESTIMATES
# ==========================================

training_metrics = []

for name, weights in portfolios.items():

    training_metrics.append({
        "portfolio": name,
        "expected_annual_return":
            portfolio_return(weights),
        "expected_annual_volatility":
            portfolio_volatility(weights),
        "expected_sharpe_ratio":
            portfolio_sharpe(weights),
        "number_of_holdings":
            int(np.sum(weights > 0.0001)),
        "maximum_asset_weight":
            weights.max()
    })

training_df = pd.DataFrame(
    training_metrics
)

training_df.to_csv(
    PROCESSED_DIR / "portfolio_training_metrics.csv",
    index=False
)


# ==========================================
# 6. MONTE CARLO PORTFOLIO SIMULATION
# ==========================================

print("\nGenerating random portfolios...")

random_weights = []

while len(random_weights) < NUM_PORTFOLIOS:

    candidates = rng.dirichlet(
        np.ones(n_assets),
        size=5000
    )

    valid = candidates[
        candidates.max(axis=1) <= MAX_WEIGHT
    ]

    random_weights.extend(valid)

random_weights = np.array(
    random_weights[:NUM_PORTFOLIOS]
)

simulated_returns = (
    random_weights @ mean_returns
)

simulated_variances = np.einsum(
    "ij,jk,ik->i",
    random_weights,
    cov_matrix,
    random_weights
)

simulated_volatility = np.sqrt(
    np.maximum(simulated_variances, 0)
)

simulated_sharpe = (
    simulated_returns - RISK_FREE_RATE
) / simulated_volatility

simulation_df = pd.DataFrame({
    "simulation_id":
        np.arange(1, NUM_PORTFOLIOS + 1),
    "expected_return": simulated_returns,
    "expected_volatility": simulated_volatility,
    "sharpe_ratio": simulated_sharpe
})

for i, ticker in enumerate(assets):

    simulation_df[f"weight_{ticker}"] = (
        random_weights[:, i]
    )

simulation_df.to_csv(
    PROCESSED_DIR / "portfolio_simulations.csv",
    index=False
)


# ==========================================
# 7. EFFICIENT FRONTIER
# ==========================================

# Highest feasible return under weight limits
maximum_return_weights = optimise(
    lambda w: -portfolio_return(w)
)

minimum_target = portfolio_return(
    minimum_variance_weights
)

maximum_target = portfolio_return(
    maximum_return_weights
)

target_returns = np.linspace(
    minimum_target,
    maximum_target,
    60
)

frontier_records = []

for target in target_returns:

    target_constraint = {
        "type": "eq",
        "fun": lambda w, t=target:
            portfolio_return(w) - t
    }

    try:

        weights = optimise(
            portfolio_variance,
            [target_constraint]
        )

        frontier_records.append({
            "expected_return":
                portfolio_return(weights),
            "expected_volatility":
                portfolio_volatility(weights),
            "sharpe_ratio":
                portfolio_sharpe(weights)
        })

    except RuntimeError:

        print(
            f"Frontier target skipped: {target:.4f}"
        )

frontier_df = pd.DataFrame(
    frontier_records
)

assert not frontier_df.empty

frontier_df.to_csv(
    PROCESSED_DIR / "efficient_frontier.csv",
    index=False
)


# ==========================================
# 8. OUT-OF-SAMPLE PORTFOLIO EVALUATION
# ==========================================

# Fixed target weights imply daily rebalancing.
# Transaction costs are excluded at this stage.

test_metrics = []
daily_records = []

benchmark_returns = test["SPY"]

for name, weights in portfolios.items():

    daily_return = pd.Series(
        test.to_numpy() @ weights,
        index=test.index
    )

    wealth = (
        INITIAL_CAPITAL
        * (1 + daily_return).cumprod()
    )

    running_peak = wealth.cummax().clip(
        lower=INITIAL_CAPITAL
    )

    drawdown = wealth / running_peak - 1

    total_return = (
        wealth.iloc[-1] / INITIAL_CAPITAL - 1
    )

    cagr = (
        (1 + total_return)
        ** (TRADING_DAYS / len(daily_return))
        - 1
    )

    annual_return = (
        daily_return.mean() * TRADING_DAYS
    )

    volatility = (
        daily_return.std()
        * np.sqrt(TRADING_DAYS)
    )

    sharpe = (
        annual_return - RISK_FREE_RATE
    ) / volatility

    downside = np.minimum(
        daily_return
        - RISK_FREE_RATE / TRADING_DAYS,
        0
    )

    downside_risk = (
        np.sqrt(np.mean(downside ** 2))
        * np.sqrt(TRADING_DAYS)
    )

    sortino = (
        (annual_return - RISK_FREE_RATE)
        / downside_risk
        if downside_risk > 0 else np.nan
    )

    var_threshold = daily_return.quantile(0.05)

    cvar = -daily_return[
        daily_return <= var_threshold
    ].mean()

    beta = (
        daily_return.cov(benchmark_returns)
        / benchmark_returns.var()
    )

    alpha = (
        annual_return - RISK_FREE_RATE
        - beta * (
            benchmark_returns.mean()
            * TRADING_DAYS
            - RISK_FREE_RATE
        )
    )

    test_metrics.append({
        "portfolio": name,
        "start_date": test.index.min(),
        "end_date": test.index.max(),
        "observations": len(daily_return),
        "initial_value": INITIAL_CAPITAL,
        "final_value": wealth.iloc[-1],
        "total_return": total_return,
        "cagr": cagr,
        "annual_return": annual_return,
        "annual_volatility": volatility,
        "sharpe_ratio": sharpe,
        "sortino_ratio": sortino,
        "max_drawdown": drawdown.min(),
        "var_95_daily": -var_threshold,
        "cvar_95_daily": cvar,
        "beta": beta,
        "alpha": alpha,
        "win_rate": (daily_return > 0).mean()
    })

    daily_records.append(
        pd.DataFrame({
            "date": test.index,
            "portfolio": name,
            "daily_return": daily_return.values,
            "portfolio_value": wealth.values,
            "cumulative_return":
                wealth.values / INITIAL_CAPITAL - 1,
            "drawdown": drawdown.values
        })
    )

test_df = pd.DataFrame(test_metrics)

test_df.to_csv(
    PROCESSED_DIR / "portfolio_test_metrics.csv",
    index=False
)

daily_df = pd.concat(
    daily_records,
    ignore_index=True
)

daily_df.to_csv(
    PROCESSED_DIR / "portfolio_daily_performance.csv",
    index=False
)


# ==========================================
# 9. VISUALISATIONS
# ==========================================

# Chart 1: Efficient frontier
plt.figure(figsize=(13, 8))

scatter = plt.scatter(
    simulated_volatility * 100,
    simulated_returns * 100,
    c=simulated_sharpe,
    cmap="viridis",
    alpha=0.4,
    s=12
)

plt.colorbar(
    scatter,
    label="Sharpe Ratio"
)

plt.plot(
    frontier_df["expected_volatility"] * 100,
    frontier_df["expected_return"] * 100,
    color="red",
    linewidth=2.5,
    label="Efficient Frontier"
)

for _, row in training_df.iterrows():

    x = row["expected_annual_volatility"] * 100
    y = row["expected_annual_return"] * 100

    plt.scatter(
        x, y,
        s=130,
        marker="*",
        edgecolor="black",
        zorder=5
    )

    plt.annotate(
        row["portfolio"],
        (x, y),
        xytext=(7, 5),
        textcoords="offset points",
        fontsize=9
    )

plt.title("Markowitz Efficient Frontier - Training Data")
plt.xlabel("Expected Annual Volatility (%)")
plt.ylabel("Expected Annual Return (%)")
plt.legend()
plt.grid(alpha=0.2)
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "11_efficient_frontier.png",
    dpi=300
)

plt.close()


# Chart 2: Portfolio asset allocation
allocation_matrix = weights_df.pivot(
    index="portfolio",
    columns="ticker",
    values="weight"
)

allocation_matrix.plot(
    kind="barh",
    stacked=True,
    figsize=(15, 8),
    colormap="tab20"
)

plt.title("Model Portfolio Asset Allocation")
plt.xlabel("Portfolio Weight")
plt.ylabel("Portfolio")
plt.legend(
    bbox_to_anchor=(1.02, 1),
    loc="upper left"
)

plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "12_portfolio_allocation.png",
    dpi=300
)

plt.close()


# Chart 3: Out-of-sample portfolio performance
plt.figure(figsize=(14, 8))

for name, group in daily_df.groupby("portfolio"):

    plt.plot(
        group["date"],
        group["portfolio_value"],
        label=name,
        linewidth=1.8
    )

plt.title("Out-of-Sample Portfolio Performance")
plt.xlabel("Date")
plt.ylabel("Portfolio Value (USD)")
plt.legend()
plt.grid(alpha=0.2)
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "13_portfolio_performance.png",
    dpi=300
)

plt.close()


# Chart 4: Portfolio drawdowns
plt.figure(figsize=(14, 7))

for name, group in daily_df.groupby("portfolio"):

    plt.plot(
        group["date"],
        group["drawdown"] * 100,
        label=name
    )

plt.title("Out-of-Sample Portfolio Drawdowns")
plt.xlabel("Date")
plt.ylabel("Drawdown (%)")
plt.legend()
plt.grid(alpha=0.2)
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "14_portfolio_drawdowns.png",
    dpi=300
)

plt.close()


# Chart 5: Portfolio Sharpe ratio comparison
ranked = test_df.sort_values(
    "sharpe_ratio"
)

plt.figure(figsize=(11, 6))

plt.barh(
    ranked["portfolio"],
    ranked["sharpe_ratio"],
    color="steelblue"
)

plt.title("Out-of-Sample Risk-Adjusted Performance")
plt.xlabel("Sharpe Ratio")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "15_portfolio_sharpe_comparison.png",
    dpi=300
)

plt.close()


# ==========================================
# 10. VALIDATION
# ==========================================

assert len(simulation_df) == NUM_PORTFOLIOS

assert np.allclose(
    random_weights.sum(axis=1),
    1
)

assert (
    random_weights.max()
    <= MAX_WEIGHT + 1e-8
)

assert (
    test_df["cvar_95_daily"]
    >= test_df["var_95_daily"] - 1e-10
).all()

assert (
    test_df["max_drawdown"] <= 0
).all()

assert len(daily_df) == (
    len(test) * len(portfolios)
)

assert portfolio_volatility(
    minimum_variance_weights
) <= portfolio_volatility(
    equal_weights
) + 1e-7

benchmark = test_df.loc[
    test_df["portfolio"] == "SPY Benchmark"
].iloc[0]

assert np.isclose(benchmark["beta"], 1)
assert np.isclose(benchmark["alpha"], 0)


# ==========================================
# 11. FINAL SUMMARY
# ==========================================

print("\nTRAINING PORTFOLIO METRICS")

print(
    training_df.round(4).to_string(index=False)
)

print("\nOUT-OF-SAMPLE PORTFOLIO PERFORMANCE")

summary = test_df[[
    "portfolio",
    "final_value",
    "cagr",
    "annual_volatility",
    "sharpe_ratio",
    "max_drawdown",
    "var_95_daily"
]].copy()

for column in [
    "cagr",
    "annual_volatility",
    "max_drawdown",
    "var_95_daily"
]:

    summary[column] = (
        summary[column] * 100
    ).map(lambda x: f"{x:.2f}%")

print(
    summary.round(3).to_string(index=False)
)

print("\n" + "=" * 60)
print("PORTFOLIO OPTIMISATION COMPLETED")
print("=" * 60)

print("Model portfolios:", len(portfolios) - 1)
print("Benchmarks:", 1)
print("Simulated portfolios:", len(simulation_df))
print("Efficient frontier points:", len(frontier_df))
print("Daily portfolio records:", len(daily_df))

print(
    "Highest test-period Sharpe:",
    test_df.loc[
        test_df["sharpe_ratio"].idxmax(),
        "portfolio"
    ]
)

print(
    "Lowest test-period volatility:",
    test_df.loc[
        test_df["annual_volatility"].idxmin(),
        "portfolio"
    ]
)

print("All portfolio validation checks passed.")
print("Processed files:", PROCESSED_DIR)
print("Charts:", FIGURE_DIR)
