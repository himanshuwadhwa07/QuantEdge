
-- =====================================================
-- QUANTEDGE
-- DATABASE VALIDATION AND DATA QUALITY AUDIT
-- =====================================================

USE quantedge;


-- =====================================================
-- 1. COMPLETE DATABASE RECORD COUNTS
-- =====================================================

WITH table_counts AS (

    SELECT 'assets' AS table_name,
           COUNT(*) AS total_records FROM assets

    UNION ALL
    SELECT 'market_prices',
           COUNT(*) FROM market_prices

    UNION ALL
    SELECT 'macro_indicators',
           COUNT(*) FROM macro_indicators

    UNION ALL
    SELECT 'macroeconomic_data',
           COUNT(*) FROM macroeconomic_data

    UNION ALL
    SELECT 'asset_financial_metrics',
           COUNT(*) FROM asset_financial_metrics

    UNION ALL
    SELECT 'daily_financial_analytics',
           COUNT(*) FROM daily_financial_analytics

    UNION ALL
    SELECT 'portfolios',
           COUNT(*) FROM portfolios

    UNION ALL
    SELECT 'portfolio_weights',
           COUNT(*) FROM portfolio_weights

    UNION ALL
    SELECT 'portfolio_training_metrics',
           COUNT(*) FROM portfolio_training_metrics

    UNION ALL
    SELECT 'portfolio_test_metrics',
           COUNT(*) FROM portfolio_test_metrics

    UNION ALL
    SELECT 'portfolio_simulations',
           COUNT(*) FROM portfolio_simulations

    UNION ALL
    SELECT 'simulation_weights',
           COUNT(*) FROM simulation_weights

    UNION ALL
    SELECT 'efficient_frontier',
           COUNT(*) FROM efficient_frontier

    UNION ALL
    SELECT 'portfolio_daily_performance',
           COUNT(*) FROM portfolio_daily_performance

    UNION ALL
    SELECT 'backtest_metrics',
           COUNT(*) FROM backtest_metrics

    UNION ALL
    SELECT 'backtest_daily',
           COUNT(*) FROM backtest_daily

    UNION ALL
    SELECT 'historical_stress_tests',
           COUNT(*) FROM historical_stress_tests

    UNION ALL
    SELECT 'hypothetical_stress_tests',
           COUNT(*) FROM hypothetical_stress_tests

    UNION ALL
    SELECT 'stress_scenario_assumptions',
           COUNT(*) FROM stress_scenario_assumptions

    UNION ALL
    SELECT 'asset_correlations',
           COUNT(*) FROM asset_correlations

    UNION ALL
    SELECT 'asset_covariances',
           COUNT(*) FROM asset_covariances

    UNION ALL
    SELECT 'annual_asset_returns',
           COUNT(*) FROM annual_asset_returns
)

SELECT
    COALESCE(table_name, 'TOTAL DATABASE RECORDS')
        AS table_name,
    SUM(total_records) AS total_records

FROM table_counts

GROUP BY table_name WITH ROLLUP;


-- =====================================================
-- 2. MARKET DATA COVERAGE
-- =====================================================

SELECT
    COUNT(DISTINCT ticker) AS total_assets,
    COUNT(DISTINCT date) AS trading_days,
    MIN(date) AS earliest_date,
    MAX(date) AS latest_date,
    COUNT(*) AS total_observations

FROM market_prices;


-- =====================================================
-- 3. INDIVIDUAL ASSET COMPLETENESS
-- =====================================================

WITH benchmark_coverage AS (

    SELECT COUNT(*) AS expected_records
    FROM market_prices
    WHERE ticker = 'SPY'

)

SELECT
    a.ticker,
    a.sector,

    COUNT(m.date) AS actual_records,

    b.expected_records,

    ROUND(
        COUNT(m.date) * 100.0
        / b.expected_records,
        2
    ) AS completeness_percent,

    CASE
        WHEN COUNT(m.date) = b.expected_records
        THEN 'PASS'
        ELSE 'FAIL'
    END AS validation_status

FROM assets a

LEFT JOIN market_prices m
    ON a.ticker = m.ticker

CROSS JOIN benchmark_coverage b

GROUP BY
    a.ticker,
    a.sector,
    b.expected_records

ORDER BY a.ticker;


-- =====================================================
-- 4. INVALID MARKET PRICE VALIDATION
-- =====================================================

SELECT
    COUNT(*) AS invalid_market_records,

    CASE
        WHEN COUNT(*) = 0 THEN 'PASS'
        ELSE 'FAIL'
    END AS validation_status

FROM market_prices

WHERE
    open <= 0
    OR high <= 0
    OR low <= 0
    OR close <= 0
    OR adj_close <= 0
    OR volume < 0
    OR high < low
    OR high < open
    OR high < close
    OR low > open
    OR low > close;


-- =====================================================
-- 5. DUPLICATE MARKET RECORD VALIDATION
-- =====================================================

SELECT
    COUNT(*) AS duplicate_key_groups,

    CASE
        WHEN COUNT(*) = 0 THEN 'PASS'
        ELSE 'FAIL'
    END AS validation_status

FROM (

    SELECT
        ticker,
        date

    FROM market_prices

    GROUP BY ticker, date

    HAVING COUNT(*) > 1

) AS duplicate_records;


-- =====================================================
-- 6. MACROECONOMIC DATA QUALITY
-- =====================================================

SELECT
    i.series_id,
    i.indicator,
    i.frequency,

    COUNT(m.date) AS total_records,

    COUNT(m.value) AS valid_observations,

    SUM(
        CASE
            WHEN m.date IS NOT NULL
                 AND m.value IS NULL
            THEN 1
            ELSE 0
        END
    ) AS missing_observations,

    ROUND(
        COUNT(m.value) * 100.0
        / NULLIF(COUNT(m.date), 0),
        2
    ) AS completeness_percent

FROM macro_indicators i

LEFT JOIN macroeconomic_data m
    ON i.series_id = m.series_id

GROUP BY
    i.series_id,
    i.indicator,
    i.frequency

ORDER BY i.series_id;


-- =====================================================
-- 7. RETURN OUTLIER MONITORING
-- =====================================================

SELECT
    ticker,

    COUNT(*) AS total_records,

    SUM(is_return_outlier) AS flagged_outliers,

    ROUND(
        SUM(is_return_outlier) * 100.0
        / COUNT(*),
        2
    ) AS outlier_percentage

FROM market_prices

GROUP BY ticker

ORDER BY flagged_outliers DESC;


-- =====================================================
-- 8. PORTFOLIO WEIGHT RECONCILIATION
-- =====================================================

SELECT
    p.portfolio,

    COUNT(w.ticker) AS allocation_records,

    ROUND(SUM(w.weight), 8) AS total_weight,

    ROUND(
        SUM(w.initial_allocation_usd),
        2
    ) AS total_initial_allocation,

    CASE
        WHEN ABS(SUM(w.weight) - 1.0) < 0.000001
        THEN 'PASS'
        ELSE 'FAIL'
    END AS validation_status

FROM portfolios p

LEFT JOIN portfolio_weights w
    ON p.portfolio = w.portfolio

GROUP BY p.portfolio;


-- =====================================================
-- 9. MONTE CARLO SIMULATION VALIDATION
-- =====================================================

WITH simulation_validation AS (

    SELECT
        s.simulation_id,

        COUNT(w.ticker) AS asset_count,

        SUM(w.weight) AS total_weight,

        MAX(w.weight) AS maximum_weight,

        COUNT(w.weight) AS valid_weights

    FROM portfolio_simulations s

    LEFT JOIN simulation_weights w
        ON s.simulation_id = w.simulation_id

    GROUP BY s.simulation_id

)

SELECT
    COUNT(*) AS total_simulations,

    SUM(
        CASE
            WHEN asset_count = (
                SELECT COUNT(*) FROM assets
            )
            AND valid_weights = asset_count
            AND ABS(total_weight - 1.0) < 0.000001
            AND maximum_weight <= 0.2500001

            THEN 1
            ELSE 0
        END
    ) AS valid_simulations,

    SUM(
        CASE
            WHEN asset_count = (
                SELECT COUNT(*) FROM assets
            )
            AND valid_weights = asset_count
            AND ABS(total_weight - 1.0) < 0.000001
            AND maximum_weight <= 0.2500001

            THEN 0
            ELSE 1
        END
    ) AS invalid_simulations

FROM simulation_validation;


-- =====================================================
-- 10. CORRELATION MATRIX VALIDATION
-- =====================================================

SELECT
    COUNT(*) AS correlation_records,

    SUM(
        CASE
            WHEN ticker_1 = ticker_2
            AND ABS(correlation - 1.0) < 0.000001
            THEN 1
            ELSE 0
        END
    ) AS valid_diagonal_values,

    SUM(
        CASE
            WHEN correlation < -1.0000001
            OR correlation > 1.0000001
            THEN 1
            ELSE 0
        END
    ) AS invalid_correlations

FROM asset_correlations;


-- =====================================================
-- 11. BACKTEST FINAL VALUE RECONCILIATION
-- =====================================================

WITH latest_backtest AS (

    SELECT
        portfolio,
        date,
        portfolio_value,

        ROW_NUMBER() OVER (
            PARTITION BY portfolio
            ORDER BY date DESC
        ) AS row_num

    FROM backtest_daily

)

SELECT
    b.portfolio,

    l.date AS final_backtest_date,

    ROUND(b.final_value, 2)
        AS reported_final_value,

    ROUND(l.portfolio_value, 2)
        AS actual_final_value,

    ROUND(
        ABS(b.final_value - l.portfolio_value),
        4
    ) AS difference,

    CASE
        WHEN ABS(
            b.final_value - l.portfolio_value
        ) < 0.01

        THEN 'PASS'
        ELSE 'FAIL'
    END AS validation_status

FROM backtest_metrics b

LEFT JOIN latest_backtest l
    ON b.portfolio = l.portfolio
    AND l.row_num = 1

ORDER BY b.final_value DESC;


-- =====================================================
-- 12. MARKET AND ANALYTICS RECORD RECONCILIATION
-- =====================================================

SELECT
    COUNT(*) AS market_records,

    COUNT(d.ticker) AS matched_analytical_records,

    COUNT(*) - COUNT(d.ticker)
        AS unmatched_records,

    CASE
        WHEN COUNT(*) = COUNT(d.ticker)
        THEN 'PASS'
        ELSE 'FAIL'
    END AS validation_status

FROM market_prices m

LEFT JOIN daily_financial_analytics d
    ON m.ticker = d.ticker
    AND m.date = d.date;
