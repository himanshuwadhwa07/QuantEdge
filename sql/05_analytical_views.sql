
-- =====================================================
-- QUANTEDGE
-- BUSINESS INTELLIGENCE AND ANALYTICAL VIEWS
-- =====================================================

USE quantedge;


-- =====================================================
-- 1. ASSET OVERVIEW
-- =====================================================

CREATE OR REPLACE VIEW vw_asset_overview AS

SELECT
    a.ticker,
    a.sector,

    m.observations,
    m.start_date,
    m.end_date,

    m.total_return,
    m.cagr,
    m.annual_return,
    m.annual_volatility,

    m.sharpe_ratio,
    m.sortino_ratio,
    m.calmar_ratio,

    m.max_drawdown,
    m.beta,
    m.alpha,

    m.var_95_daily,
    m.cvar_95_daily,
    m.win_rate,

    m.skewness,
    m.excess_kurtosis,
    m.sharpe_rank,

    CASE
        WHEN m.annual_volatility < 0.20
            THEN 'Low Volatility'

        WHEN m.annual_volatility < 0.35
            THEN 'Moderate Volatility'

        WHEN m.annual_volatility < 0.50
            THEN 'High Volatility'

        ELSE 'Very High Volatility'

    END AS risk_category

FROM assets a

JOIN asset_financial_metrics m
    ON a.ticker = m.ticker;


-- =====================================================
-- 2. DAILY MARKET INTELLIGENCE
-- =====================================================

CREATE OR REPLACE VIEW vw_market_daily AS

SELECT
    m.date,
    m.ticker,
    a.sector,

    YEAR(m.date) AS observation_year,
    MONTH(m.date) AS observation_month,

    m.open,
    m.high,
    m.low,
    m.close,
    m.adj_close,
    m.volume,

    m.daily_return,
    m.return_zscore,
    m.is_return_outlier,

    d.cumulative_return,
    d.drawdown,

    d.rolling_30d_volatility,
    d.rolling_90d_volatility,

    d.moving_average_50d,
    d.moving_average_200d

FROM market_prices m

JOIN assets a
    ON m.ticker = a.ticker

JOIN daily_financial_analytics d
    ON m.ticker = d.ticker
    AND m.date = d.date;


-- =====================================================
-- 3. SECTOR PERFORMANCE
-- =====================================================

CREATE OR REPLACE VIEW vw_sector_performance AS

SELECT
    a.sector,

    COUNT(*) AS number_of_assets,

    AVG(m.cagr) AS average_cagr,

    AVG(m.annual_return)
        AS average_annual_return,

    AVG(m.annual_volatility)
        AS average_volatility,

    AVG(m.sharpe_ratio)
        AS average_sharpe_ratio,

    AVG(m.beta) AS average_beta,

    AVG(m.max_drawdown)
        AS average_max_drawdown,

    MAX(m.cagr) AS highest_asset_cagr,

    MIN(m.cagr) AS lowest_asset_cagr

FROM assets a

JOIN asset_financial_metrics m
    ON a.ticker = m.ticker

GROUP BY a.sector;


-- =====================================================
-- 4. MACROECONOMIC DASHBOARD
-- =====================================================

CREATE OR REPLACE VIEW vw_macro_dashboard AS

SELECT
    m.date,

    i.series_id,
    i.indicator,
    i.frequency,
    i.unit,
    i.source,

    m.value,

    m.is_missing_original,
    m.data_status,

    YEAR(m.date) AS observation_year,

    MONTH(m.date) AS observation_month

FROM macroeconomic_data m

JOIN macro_indicators i
    ON m.series_id = i.series_id;


-- =====================================================
-- 5. PORTFOLIO OVERVIEW
-- =====================================================

CREATE OR REPLACE VIEW vw_portfolio_overview AS

SELECT
    p.portfolio,
    p.strategy,

    t.expected_annual_return,
    t.expected_annual_volatility,
    t.expected_sharpe_ratio,

    t.number_of_holdings,
    t.maximum_asset_weight,

    o.start_date AS backtest_start_date,
    o.end_date AS backtest_end_date,

    o.initial_value,

    b.final_value,
    b.total_return,
    b.cagr,
    b.annual_return,
    b.annual_volatility,

    b.sharpe_ratio,
    b.max_drawdown,

    b.var_95_daily,
    b.cvar_95_daily,

    b.total_transaction_cost,
    b.total_turnover,

    b.final_value_without_costs,
    b.transaction_cost_impact,

    b.annual_active_return,
    b.tracking_error,
    b.information_ratio,

    b.final_value - o.initial_value
        AS net_profit_usd,

    DENSE_RANK() OVER (
        ORDER BY b.cagr DESC
    ) AS return_rank,

    DENSE_RANK() OVER (
        ORDER BY b.sharpe_ratio DESC
    ) AS risk_adjusted_rank

FROM portfolios p

JOIN portfolio_training_metrics t
    ON p.portfolio = t.portfolio

JOIN portfolio_test_metrics o
    ON p.portfolio = o.portfolio

JOIN backtest_metrics b
    ON p.portfolio = b.portfolio;


-- =====================================================
-- 6. PORTFOLIO ASSET ALLOCATION
-- =====================================================

CREATE OR REPLACE VIEW vw_portfolio_allocation AS

SELECT
    w.portfolio,
    p.strategy,

    w.ticker,
    a.sector,

    w.weight,
    w.initial_allocation_usd,

    w.risk_contribution,
    w.risk_contribution_share,

    CASE
        WHEN w.weight > 0.000001
            THEN 'Active Holding'

        ELSE 'Unallocated'

    END AS holding_status

FROM portfolio_weights w

JOIN portfolios p
    ON w.portfolio = p.portfolio

JOIN assets a
    ON w.ticker = a.ticker;


-- =====================================================
-- 7. PORTFOLIO SECTOR EXPOSURE
-- =====================================================

CREATE OR REPLACE VIEW vw_sector_exposure AS

SELECT
    w.portfolio,
    a.sector,

    SUM(w.weight) AS sector_weight,

    SUM(w.initial_allocation_usd)
        AS sector_allocation_usd,

    SUM(w.risk_contribution_share)
        AS sector_risk_contribution,

    SUM(
        CASE
            WHEN w.weight > 0.000001
            THEN 1
            ELSE 0
        END
    ) AS active_holdings

FROM portfolio_weights w

JOIN assets a
    ON w.ticker = a.ticker

GROUP BY
    w.portfolio,
    a.sector;


-- =====================================================
-- 8. PORTFOLIO TIME-SERIES PERFORMANCE
-- =====================================================

CREATE OR REPLACE VIEW vw_portfolio_timeseries AS

SELECT
    b.date,
    b.portfolio,
    p.strategy,

    YEAR(b.date) AS observation_year,

    MONTH(b.date) AS observation_month,

    b.portfolio_value,
    b.daily_return,
    b.cumulative_return,
    b.drawdown,

    b.transaction_cost,
    b.turnover,

    b.rolling_90d_sharpe,

    b.portfolio_value - 100000
        AS cumulative_profit_usd

FROM backtest_daily b

JOIN portfolios p
    ON b.portfolio = p.portfolio;


-- =====================================================
-- 9. MONTHLY COMPOUNDED PORTFOLIO RETURNS
-- =====================================================

CREATE OR REPLACE VIEW vw_monthly_returns AS

SELECT
    portfolio,

    YEAR(date) AS return_year,

    MONTH(date) AS return_month,

    DATE_FORMAT(
        MIN(date),
        '%Y-%m-01'
    ) AS month_start,

    COUNT(*) AS trading_days,

    EXP(
        SUM(LN(1 + daily_return))
    ) - 1 AS monthly_return,

    SUM(transaction_cost)
        AS monthly_transaction_cost,

    SUM(turnover) AS monthly_turnover

FROM backtest_daily

GROUP BY
    portfolio,
    YEAR(date),
    MONTH(date);


-- =====================================================
-- 10. BENCHMARK PERFORMANCE COMPARISON
-- =====================================================

CREATE OR REPLACE VIEW vw_benchmark_comparison AS

SELECT
    p.portfolio,

    p.cagr AS portfolio_cagr,

    b.cagr AS benchmark_cagr,

    p.cagr - b.cagr AS excess_cagr,

    p.sharpe_ratio AS portfolio_sharpe,

    b.sharpe_ratio AS benchmark_sharpe,

    p.sharpe_ratio - b.sharpe_ratio
        AS sharpe_difference,

    p.final_value AS portfolio_final_value,

    b.final_value AS benchmark_final_value,

    p.final_value - b.final_value
        AS excess_final_value,

    p.max_drawdown AS portfolio_drawdown,

    b.max_drawdown AS benchmark_drawdown,

    p.tracking_error,
    p.information_ratio,

    CASE
        WHEN p.cagr > b.cagr
            THEN 'Outperformed'

        WHEN p.cagr < b.cagr
            THEN 'Underperformed'

        ELSE 'Matched Benchmark'

    END AS benchmark_status

FROM backtest_metrics p

CROSS JOIN backtest_metrics b

WHERE b.portfolio LIKE '%SPY%';


-- =====================================================
-- 11. COMBINED STRESS TEST DASHBOARD
-- =====================================================

CREATE OR REPLACE VIEW vw_stress_test_dashboard AS

SELECT
    'Historical' AS stress_type,

    scenario,
    portfolio,

    start_date,
    end_date,

    scenario_return AS scenario_impact,

    max_drawdown,

    final_value AS stressed_value,

    final_value - 100000
        AS profit_loss_usd

FROM historical_stress_tests

UNION ALL

SELECT
    'Hypothetical' AS stress_type,

    scenario,
    portfolio,

    NULL AS start_date,
    NULL AS end_date,

    portfolio_impact AS scenario_impact,

    NULL AS max_drawdown,

    stressed_value,

    profit_loss_usd

FROM hypothetical_stress_tests;


-- =====================================================
-- 12. ASSET CORRELATION DASHBOARD
-- =====================================================

CREATE OR REPLACE VIEW vw_correlation_dashboard AS

SELECT
    c.ticker_1,
    a1.sector AS sector_1,

    c.ticker_2,
    a2.sector AS sector_2,

    c.correlation,

    v.annual_covariance,

    CASE
        WHEN c.correlation < 0
            THEN 'Negative Correlation'

        WHEN c.correlation < 0.30
            THEN 'Low Positive Correlation'

        WHEN c.correlation < 0.70
            THEN 'Moderate Positive Correlation'

        ELSE 'High Positive Correlation'

    END AS correlation_category

FROM asset_correlations c

JOIN asset_covariances v
    ON c.ticker_1 = v.ticker_1
    AND c.ticker_2 = v.ticker_2

JOIN assets a1
    ON c.ticker_1 = a1.ticker

JOIN assets a2
    ON c.ticker_2 = a2.ticker;


-- =====================================================
-- 13. EFFICIENT FRONTIER DASHBOARD
-- =====================================================

CREATE OR REPLACE VIEW vw_efficient_frontier AS

SELECT
    simulation_id AS point_id,

    'Monte Carlo Simulation' AS point_type,

    expected_return,
    expected_volatility,
    sharpe_ratio

FROM portfolio_simulations

UNION ALL

SELECT
    frontier_id AS point_id,

    'Efficient Frontier' AS point_type,

    expected_return,
    expected_volatility,
    sharpe_ratio

FROM efficient_frontier;


-- =====================================================
-- 14. ANNUAL ASSET RETURNS
-- =====================================================

CREATE OR REPLACE VIEW vw_annual_returns AS

SELECT
    r.year,
    r.ticker,
    a.sector,

    r.annual_return,

    DENSE_RANK() OVER (
        PARTITION BY r.year
        ORDER BY r.annual_return DESC
    ) AS annual_return_rank

FROM annual_asset_returns r

JOIN assets a
    ON r.ticker = a.ticker;


-- =====================================================
-- 15. DATA QUALITY MONITORING
-- =====================================================

CREATE OR REPLACE VIEW vw_data_quality AS

SELECT
    'Market Records' AS quality_metric,
    COUNT(*) AS metric_value

FROM market_prices

UNION ALL

SELECT
    'Financial Assets',
    COUNT(*)

FROM assets

UNION ALL

SELECT
    'Trading Days',
    COUNT(DISTINCT date)

FROM market_prices

UNION ALL

SELECT
    'Flagged Return Outliers',
    COALESCE(SUM(is_return_outlier), 0)

FROM market_prices

UNION ALL

SELECT
    'Missing Daily Returns',
    COUNT(*)

FROM market_prices

WHERE daily_return IS NULL

UNION ALL

SELECT
    'Macroeconomic Observations',
    COUNT(*)

FROM macroeconomic_data

UNION ALL

SELECT
    'Missing Macro Observations',
    COUNT(*)

FROM macroeconomic_data

WHERE value IS NULL

UNION ALL

SELECT
    'Monte Carlo Simulations',
    COUNT(*)

FROM portfolio_simulations

UNION ALL

SELECT
    'Simulated Asset Allocations',
    COUNT(*)

FROM simulation_weights

UNION ALL

SELECT
    'Portfolio Strategies',
    COUNT(*)

FROM portfolios

UNION ALL

SELECT
    'Unmatched Market Records',
    COUNT(*)

FROM market_prices m

LEFT JOIN daily_financial_analytics d
    ON m.ticker = d.ticker
    AND m.date = d.date

WHERE d.ticker IS NULL;


-- =====================================================
-- VERIFY DATABASE OBJECTS
-- =====================================================

SELECT
    table_type,
    COUNT(*) AS total_objects

FROM information_schema.tables

WHERE table_schema = 'quantedge'

GROUP BY table_type;


-- =====================================================
-- VERIFY ANALYTICAL VIEWS
-- =====================================================

SELECT
    table_name AS view_name

FROM information_schema.views

WHERE table_schema = 'quantedge'

ORDER BY table_name;


-- =====================================================
-- TEST DASHBOARD VIEWS
-- =====================================================

SELECT * FROM vw_asset_overview;

SELECT * FROM vw_portfolio_overview;

SELECT * FROM vw_sector_performance;

SELECT * FROM vw_data_quality;


-- =====================================================
-- END OF ANALYTICAL VIEWS
-- =====================================================
