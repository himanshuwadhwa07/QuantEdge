# QuantEdge — Multi-Asset Portfolio Analytics & Financial Risk Intelligence

An end-to-end financial analytics project that transforms historical US-listed asset prices and economic observations into validated data, portfolio strategies, risk analytics and interactive dashboards. Built as a student portfolio project, not a live trading system.

## Architecture
```mermaid
flowchart TD
 A[Yahoo Finance] --> C[Python ingestion and validation]
 B[FRED] --> C
 C --> D[Cleaned CSV datasets]
 D --> E[Financial metrics and portfolio optimization]
 E --> F[Backtesting and stress testing]
 F --> G[MySQL tables and analytical views]
 G --> H[Excel snapshot dashboard]
 G --> I[Power BI report]
```
## Scope
20 assets, six economic indicators, six portfolio strategies including SPY, 10,000 simulated allocations, 22 database tables and 15 analytical views. Market snapshot: 2 January 2020 to 11 December 2026. Training: 2020–2023; evaluation: 2024–2026 (partial final year).

## Results (monthly rebalancing, net of modeled costs)
| Strategy | Final value (USD) | CAGR | Volatility | Sharpe | Max drawdown |
|---|---:|---:|---:|---:|---:|
| Risk Parity | 173,818.51 | 20.72% | 12.10% | 1.286 | -11.65% |
| Maximum Sharpe | 194,955.22 | 25.53% | 16.54% | 1.215 | -17.24% |
| Equal Weight | 167,540.92 | 19.21% | 12.96% | 1.112 | -14.11% |
| Minimum Variance | 152,173.90 | 15.37% | 9.91% | 1.089 | -8.10% |
| Defensive | 151,435.26 | 15.18% | 10.22% | 1.043 | -7.15% |
| SPY Benchmark | 153,241.14 | 15.65% | 16.13% | 0.734 | -18.76% |

Maximum Sharpe produced the highest ending value; Risk Parity achieved the highest realized Sharpe; Defensive had the smallest drawdown magnitude. These are retrospective sample results, not investment recommendations.

## Data quality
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

First returns are undefined for each asset. Missing macro observations remain flagged; unusual returns are retained rather than automatically deleted.

## Project layout
```
QuantEdge/
  src/             Python pipeline
  sql/             Schema, validation, queries and views
  data/raw/        Source CSVs
  data/processed/  Cleaned and analytical CSVs
  reports/         Audit outputs and figures
  excel/           Financial dashboard
  powerbi/         Risk intelligence report
  notebooks/       Optional exploration
  .env.example     Configuration template
```
## Dashboards
Excel: executive KPIs, portfolio selection, growth, allocation, risk-return, monthly and correlation heatmaps, pivot analysis and quality. Power BI: Executive Overview, Portfolio Risk Intelligence, Stress Testing, Macroeconomic & Data Quality.

## Getting started
Follow SETUP_GUIDE.md. See PROJECT_REPORT.md for methodology, DATA_DICTIONARY.md for schema, and INTERVIEW_PREPARATION.md for explanations.

## Sources and limitations
Yahoo Finance via yfinance; FRED (https://fred.stlouisfed.org/). Data rights remain with providers; check redistribution terms before sharing raw data. Fixed universe may introduce survivorship/selection bias; no point-in-time macro vintage handling; no taxes, slippage or liquidity model. ETF exposure is not look-through. No live trading or forecast accuracy claim.
