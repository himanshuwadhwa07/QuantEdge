# QuantEdge | Technical project report
## Abstract
QuantEdge integrates financial data engineering, statistical risk measurement, constrained portfolio optimization and business intelligence. It evaluates six strategies using a separate historical training and evaluation period and communicates results through SQL, Excel and Power BI.
## Objectives
Collect heterogeneous market and macro data; preserve auditability; quantify risk and return; compare constrained strategies; assess stress exposure; deliver reusable analytical views and dashboards.
## Data and quality methodology
Adjusted closing prices support return calculations; OHLC and volume support validation. Check duplicate ticker/date keys, numeric validity, positive prices, nonnegative volume and OHLC consistency. Compare trading dates to SPY. Flag absolute full-sample return z-scores above 3 for investigation, not deletion. Macro missing values remain null; no interpolation. CPI is a price index, not an inflation rate; GDP is a level, not a growth rate.
| Metric | Count |
|---|---:|
| Market Records | 34,920 |
| Financial Assets | 20 |
| Trading Days | 1,746 |
| Flagged Return Outliers | 519 |
| Missing Daily Returns | 20 |
| Macroeconomic Observations | 3,898 |
| Missing Macro Observations | 109 |
| Monte Carlo Simulations | 10,000 |
| Simulated Asset Allocations | 200,000 |
| Portfolio Strategies | 6 |
| Unmatched Market Records | 0 |

## Financial methodology
Let P(t) be adjusted price, r(t)=P(t)/P(t-1)-1, N=252 trading days, and annual risk-free rate rf=4% (fixed assumption).
- Annual arithmetic return = N × mean daily return; annual volatility = sqrt(N) × daily standard deviation.
- CAGR = (ending value / starting value)^(1 / elapsed calendar years) − 1.
- Sharpe = (annual arithmetic return − rf) / annual volatility; Sortino substitutes downside risk.
- Drawdown = value / running peak − 1; maximum drawdown is its minimum.
- Historical daily VaR95 = negative fifth percentile of returns; CVaR95 = negative mean of returns at or below that percentile. Positive values represent loss magnitude.
- Beta = covariance(asset, SPY) / variance(SPY); Jensen alpha = annual asset return − [rf + beta × (benchmark annual return − rf)].
- Tracking error = annualized standard deviation of active daily returns; information ratio = annual active return / tracking error. Benchmark self-comparison has undefined information ratio.
## Portfolio construction
Training returns (1,005 observations) estimate annual mean vector μ and covariance matrix Σ. Portfolio expected return = wᵀμ; volatility = sqrt(wᵀΣw). Long-only weights sum to one; optimized and simulated allocations are capped at 25% per asset. SPY benchmark is exempt. SLSQP solves minimum variance and maximum Sharpe objectives; approximate risk parity minimizes dispersion of risk contribution shares, where contribution share is w_i(Σw)_i/(wᵀΣw). Equal Weight assigns 5% each; Defensive uses preset weights; SPY holds one ETF. Monte Carlo uses 10,000 constrained random allocations, seed 42; 60 efficient-frontier points illustrate feasible risk-return tradeoffs.
## Evaluation
740 daily observations per strategy in the test period. Initial capital USD 100,000. The initial comparison uses daily target weights without costs; the main backtest instead rebalances monthly before the first daily return of each new month. Cost is 0.10% of gross traded notional; initial purchases, taxes and slippage are excluded. Turnover is half gross traded fraction. Gross and net monthly simulations permit cost comparison.
| Strategy | Final value (USD) | CAGR | Volatility | Sharpe | Max drawdown |
|---|---:|---:|---:|---:|---:|
| Risk Parity | 173,818.51 | 20.72% | 12.10% | 1.286 | -11.65% |
| Maximum Sharpe | 194,955.22 | 25.53% | 16.54% | 1.215 | -17.24% |
| Equal Weight | 167,540.92 | 19.21% | 12.96% | 1.112 | -14.11% |
| Minimum Variance | 152,173.90 | 15.37% | 9.91% | 1.089 | -8.10% |
| Defensive | 151,435.26 | 15.18% | 10.22% | 1.043 | -7.15% |
| SPY Benchmark | 153,241.14 | 15.65% | 16.13% | 0.734 | -18.76% |

## Interpretation
Maximum Sharpe ended at $194,955.22, versus $153,241.14 for SPY. Risk Parity achieved Sharpe 1.286 versus SPY 0.734. Minimum Variance had the lowest annual volatility (9.91%); Defensive had the smallest drawdown magnitude (7.15%). These outcomes are specific to this universe and period.
## Stress testing
Historical scenarios: COVID selloff (20 Feb–23 Mar 2020) and calendar 2022. They are retrospective exposures and overlap training, not independent out-of-sample tests. Hypothetical scenarios: recession, financial crisis, rate shock and technology crash. Apply assumed asset shocks to fixed weights: impact = sum(weight × shock); dollar P/L = initial scenario capital × impact. These shocks are assumptions, not probabilities or forecasts.
## Data engineering and BI
MySQL normalizes asset and portfolio dimensions, daily observations, simulations and weights. Primary/foreign keys and reconciliation checks protect integrity. Transactional full refresh loads parents before children and deletes in reverse order. Analytical views expose business-friendly datasets. Excel uses exported snapshots; Power BI imports MySQL views and uses DAX measures and slicers. A single portfolio selection prevents aggregating nonadditive ratios; macro indicators must be viewed separately by unit.
## Limitations and future work
Fixed asset selection, overlapping ETF holdings, constant risk-free rate, historical covariance instability, adjusted-price vendor revisions, macro release lags, partial years, and simplified execution costs. Future work: rolling walk-forward optimization, point-in-time macro data, dynamic risk-free rates, ETF look-through, liquidity and slippage models, automated tests and reproducible dependency pins.
## Conclusion
The project demonstrates a complete data-to-decision workflow, not proof of future investment performance. The principal deliverable is auditable financial analysis and transparent comparison of risk-return tradeoffs.
