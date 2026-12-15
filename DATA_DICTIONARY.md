# Data dictionary

## Analytical views and Excel sheets
Column names and row counts below are verified against the supplied Excel snapshot.

### Asset_Data — `vw_asset_overview`
20 rows. Columns: `ticker`, `sector`, `observations`, `start_date`, `end_date`, `total_return`, `cagr`, `annual_return`, `annual_volatility`, `sharpe_ratio`, `sortino_ratio`, `calmar_ratio`, `max_drawdown`, `beta`, `alpha`, `var_95_daily`, `cvar_95_daily`, `win_rate`, `skewness`, `excess_kurtosis`, `sharpe_rank`, `risk_category`

### Market_Data — `vw_market_daily`
34,920 rows. Columns: `date`, `ticker`, `sector`, `observation_year`, `observation_month`, `open`, `high`, `low`, `close`, `adj_close`, `volume`, `daily_return`, `return_zscore`, `is_return_outlier`, `cumulative_return`, `drawdown`, `rolling_30d_volatility`, `rolling_90d_volatility`, `moving_average_50d`, `moving_average_200d`

### Sector_Data — `vw_sector_performance`
6 rows. Columns: `sector`, `number_of_assets`, `average_cagr`, `average_annual_return`, `average_volatility`, `average_sharpe_ratio`, `average_beta`, `average_max_drawdown`, `highest_asset_cagr`, `lowest_asset_cagr`

### Macro_Data — `vw_macro_dashboard`
3,898 rows. Columns: `date`, `series_id`, `indicator`, `frequency`, `unit`, `source`, `value`, `is_missing_original`, `data_status`, `observation_year`, `observation_month`

### Portfolio_Data — `vw_portfolio_overview`
6 rows. Columns: `portfolio`, `strategy`, `expected_annual_return`, `expected_annual_volatility`, `expected_sharpe_ratio`, `number_of_holdings`, `maximum_asset_weight`, `backtest_start_date`, `backtest_end_date`, `initial_value`, `final_value`, `total_return`, `cagr`, `annual_return`, `annual_volatility`, `sharpe_ratio`, `max_drawdown`, `var_95_daily`, `cvar_95_daily`, `total_transaction_cost`, `total_turnover`, `final_value_without_costs`, `transaction_cost_impact`, `annual_active_return`, `tracking_error`, `information_ratio`, `net_profit_usd`, `return_rank`, `risk_adjusted_rank`

### Allocation_Data — `vw_portfolio_allocation`
120 rows. Columns: `portfolio`, `strategy`, `ticker`, `sector`, `weight`, `initial_allocation_usd`, `risk_contribution`, `risk_contribution_share`, `holding_status`

### Exposure_Data — `vw_sector_exposure`
36 rows. Columns: `portfolio`, `sector`, `sector_weight`, `sector_allocation_usd`, `sector_risk_contribution`, `active_holdings`

### Portfolio_Timeseries — `vw_portfolio_timeseries`
4,440 rows. Columns: `date`, `portfolio`, `strategy`, `observation_year`, `observation_month`, `portfolio_value`, `daily_return`, `cumulative_return`, `drawdown`, `transaction_cost`, `turnover`, `rolling_90d_sharpe`, `cumulative_profit_usd`

### Monthly_Returns — `vw_monthly_returns`
216 rows. Columns: `portfolio`, `return_year`, `return_month`, `month_start`, `trading_days`, `monthly_return`, `monthly_transaction_cost`, `monthly_turnover`

### Benchmark_Data — `vw_benchmark_comparison`
6 rows. Columns: `portfolio`, `portfolio_cagr`, `benchmark_cagr`, `excess_cagr`, `portfolio_sharpe`, `benchmark_sharpe`, `sharpe_difference`, `portfolio_final_value`, `benchmark_final_value`, `excess_final_value`, `portfolio_drawdown`, `benchmark_drawdown`, `tracking_error`, `information_ratio`, `benchmark_status`

### Stress_Data — `vw_stress_test_dashboard`
36 rows. Columns: `stress_type`, `scenario`, `portfolio`, `start_date`, `end_date`, `scenario_impact`, `max_drawdown`, `stressed_value`, `profit_loss_usd`

### Correlation_Data — `vw_correlation_dashboard`
400 rows. Columns: `ticker_1`, `sector_1`, `ticker_2`, `sector_2`, `correlation`, `annual_covariance`, `correlation_category`

### Efficient_Frontier — `vw_efficient_frontier`
10,060 rows. Columns: `point_id`, `point_type`, `expected_return`, `expected_volatility`, `sharpe_ratio`

### Annual_Returns — `vw_annual_returns`
140 rows. Columns: `year`, `ticker`, `sector`, `annual_return`, `annual_return_rank`

### Quality_Data — `vw_data_quality`
11 rows. Columns: `quality_metric`, `metric_value`

## Database tables (from project implementation history)
| Table | Grain / key |
|---|---|
| assets | ticker |
| market_prices | ticker, date |
| macro_indicators | series_id |
| macroeconomic_data | series_id, date |
| asset_financial_metrics | ticker |
| daily_financial_analytics | ticker, date |
| portfolios | portfolio |
| portfolio_weights | portfolio, ticker |
| portfolio_training_metrics | portfolio |
| portfolio_test_metrics | portfolio |
| portfolio_simulations | simulation_id |
| simulation_weights | simulation_id, ticker |
| efficient_frontier | frontier_id |
| portfolio_daily_performance | portfolio, date |
| backtest_metrics | portfolio |
| backtest_daily | portfolio, date |
| historical_stress_tests | scenario, portfolio |
| hypothetical_stress_tests | scenario, portfolio |
| stress_scenario_assumptions | scenario, ticker |
| asset_correlations | ticker_1, ticker_2 |
| asset_covariances | ticker_1, ticker_2 |
| annual_asset_returns | year, ticker |

## Units and semantics
Returns, volatility, weights, drawdowns, VaR/CVaR and turnover are fractions (0.15 = 15%); Sharpe, Sortino, beta and information ratio are unitless. USD values are nominal dollars. Volume is traded units. Correlation ranges from −1 to +1. Covariance is annualized. Drawdown is signed negative; VaR/CVaR are loss magnitudes. Missing observations and undefined ratios are null, not zero. Sector labels are project-defined; ETF is a separate category, not underlying sector exposure. Historical and hypothetical stress results have different semantics; hypothetical dates are null.

## Macro series
| ID | Indicator | Frequency | Unit |
|---|---|---|---|
| FEDFUNDS | Federal Funds Rate | Monthly | Percent |
| CPIAUCSL | Consumer Price Index | Monthly | Index |
| DGS10 | 10-Year Treasury Yield | Daily | Percent |
| UNRATE | Unemployment Rate | Monthly | Percent |
| VIXCLS | Volatility Index | Daily | Index |
| GDP | Gross Domestic Product | Quarterly | Billions USD |
