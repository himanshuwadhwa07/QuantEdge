
-- =====================================================
-- QUANTEDGE
-- ADVANCED FINANCIAL SQL ANALYTICS
-- =====================================================

USE quantedge;


-- =====================================================
-- 1. TOP 10 ASSETS BY HISTORICAL CAGR
-- Business question:
-- Which assets generated the highest annualised growth?
-- =====================================================

SELECT
    m.ticker,
    a.sector,

    ROUND(m.total_return * 100, 2)
        AS total_return_pct,

    ROUND(m.cagr * 100, 2)
        AS cagr_pct,

    ROUND(m.annual_volatility * 100, 2)
        AS volatility_pct,

    ROUND(m.sharpe_ratio, 4)
        AS sharpe_ratio,

    ROUND(m.max_drawdown * 100, 2)
        AS max_drawdown_pct

FROM asset_financial_metrics m

JOIN assets a
    ON m.ticker = a.ticker

ORDER BY m.cagr DESC

LIMIT 10;


-- =====================================================
-- 2. RISK-ADJUSTED ASSET RANKING
-- Business question:
-- Which assets generated better returns per unit of risk?
-- =====================================================

SELECT
    m.ticker,
    a.sector,

    ROUND(m.cagr * 100, 2) AS cagr_pct,

    ROUND(m.annual_volatility * 100, 2)
        AS volatility_pct,

    ROUND(m.sharpe_ratio, 4) AS sharpe_ratio,

    ROUND(m.sortino_ratio, 4) AS sortino_ratio,

    DENSE_RANK() OVER (
        ORDER BY m.sharpe_ratio DESC
    ) AS risk_adjusted_rank

FROM asset_financial_metrics m

JOIN assets a
    ON m.ticker = a.ticker

ORDER BY risk_adjusted_rank;


-- =====================================================
-- 3. SECTOR-WISE FINANCIAL PERFORMANCE
-- Business question:
-- How do the selected assets compare across sectors?
-- =====================================================

SELECT
    a.sector,

    COUNT(*) AS number_of_assets,

    ROUND(AVG(m.cagr) * 100, 2)
        AS average_asset_cagr_pct,

    ROUND(AVG(m.annual_volatility) * 100, 2)
        AS average_asset_volatility_pct,

    ROUND(AVG(m.sharpe_ratio), 4)
        AS average_sharpe_ratio,

    ROUND(AVG(m.beta), 4)
        AS average_beta,

    ROUND(AVG(m.max_drawdown) * 100, 2)
        AS average_asset_drawdown_pct

FROM asset_financial_metrics m

JOIN assets a
    ON m.ticker = a.ticker

GROUP BY a.sector

ORDER BY average_asset_cagr_pct DESC;


-- =====================================================
-- 4. BEST PERFORMING ASSET IN EACH SECTOR
-- Business question:
-- Which asset has the highest Sharpe ratio in each sector?
-- =====================================================

WITH sector_rankings AS (

    SELECT
        a.sector,
        m.ticker,
        m.cagr,
        m.sharpe_ratio,
        m.annual_volatility,

        DENSE_RANK() OVER (
            PARTITION BY a.sector
            ORDER BY m.sharpe_ratio DESC
        ) AS sector_rank

    FROM asset_financial_metrics m

    JOIN assets a
        ON m.ticker = a.ticker

)

SELECT
    sector,
    ticker,

    ROUND(cagr * 100, 2) AS cagr_pct,

    ROUND(annual_volatility * 100, 2)
        AS volatility_pct,

    ROUND(sharpe_ratio, 4) AS sharpe_ratio

FROM sector_rankings

WHERE sector_rank = 1

ORDER BY sharpe_ratio DESC;


-- =====================================================
-- 5. ASSET RISK CLASSIFICATION
-- Business question:
-- How can assets be classified by historical volatility?
-- =====================================================

SELECT
    ticker,

    ROUND(annual_volatility * 100, 2)
        AS volatility_pct,

    ROUND(beta, 4) AS market_beta,

    ROUND(var_95_daily * 100, 2)
        AS daily_var_95_pct,

    ROUND(cvar_95_daily * 100, 2)
        AS daily_cvar_95_pct,

    CASE
        WHEN annual_volatility < 0.20
            THEN 'Low Volatility'

        WHEN annual_volatility < 0.35
            THEN 'Moderate Volatility'

        WHEN annual_volatility < 0.50
            THEN 'High Volatility'

        ELSE 'Very High Volatility'

    END AS volatility_category

FROM asset_financial_metrics

ORDER BY annual_volatility DESC;


-- =====================================================
-- 6. PORTFOLIO SECTOR EXPOSURE
-- Business question:
-- How much capital is allocated to each sector?
-- =====================================================

SELECT
    w.portfolio,
    a.sector,

    COUNT(
        CASE
            WHEN w.weight > 0.000001
            THEN 1
        END
    ) AS active_holdings,

    ROUND(SUM(w.weight) * 100, 2)
        AS sector_exposure_pct,

    ROUND(SUM(w.initial_allocation_usd), 2)
        AS allocated_capital_usd

FROM portfolio_weights w

JOIN assets a
    ON w.ticker = a.ticker

GROUP BY
    w.portfolio,
    a.sector

HAVING SUM(w.weight) > 0.000001

ORDER BY
    w.portfolio,
    sector_exposure_pct DESC;


-- =====================================================
-- 7. PORTFOLIO CONCENTRATION RISK
-- Business question:
-- How diversified are the portfolio allocations?
-- =====================================================

WITH concentration AS (

    SELECT
        portfolio,

        SUM(
            CASE
                WHEN weight > 0.000001
                THEN 1
                ELSE 0
            END
        ) AS active_holdings,

        MAX(weight) AS maximum_weight,

        SUM(POWER(weight, 2)) AS hhi

    FROM portfolio_weights

    GROUP BY portfolio

)

SELECT
    portfolio,
    active_holdings,

    ROUND(maximum_weight * 100, 2)
        AS largest_allocation_pct,

    ROUND(hhi, 4)
        AS concentration_index,

    ROUND(1.0 / NULLIF(hhi, 0), 2)
        AS effective_number_of_assets,

    CASE
        WHEN hhi < 0.10
            THEN 'Low Concentration'

        WHEN hhi < 0.25
            THEN 'Moderate Concentration'

        ELSE 'High Concentration'

    END AS concentration_category

FROM concentration

ORDER BY hhi;


-- =====================================================
-- 8. PORTFOLIO PERFORMANCE COMPARISON
-- Business question:
-- Which strategy performed best after transaction costs?
-- =====================================================

SELECT
    portfolio,

    ROUND(final_value, 2)
        AS final_portfolio_value,

    ROUND(total_return * 100, 2)
        AS total_return_pct,

    ROUND(cagr * 100, 2)
        AS cagr_pct,

    ROUND(annual_volatility * 100, 2)
        AS volatility_pct,

    ROUND(sharpe_ratio, 4)
        AS sharpe_ratio,

    ROUND(max_drawdown * 100, 2)
        AS maximum_drawdown_pct,

    DENSE_RANK() OVER (
        ORDER BY cagr DESC
    ) AS return_rank,

    DENSE_RANK() OVER (
        ORDER BY sharpe_ratio DESC
    ) AS risk_adjusted_rank

FROM backtest_metrics

ORDER BY risk_adjusted_rank;


-- =====================================================
-- 9. BENCHMARK OUTPERFORMANCE
-- Business question:
-- Which portfolios outperformed the SPY benchmark?
-- =====================================================

WITH benchmark AS (

    SELECT
        cagr,
        sharpe_ratio,
        final_value,
        max_drawdown

    FROM backtest_metrics

    WHERE portfolio LIKE '%SPY%'

)

SELECT
    p.portfolio,

    ROUND(p.cagr * 100, 2)
        AS portfolio_cagr_pct,

    ROUND(b.cagr * 100, 2)
        AS benchmark_cagr_pct,

    ROUND((p.cagr - b.cagr) * 100, 2)
        AS excess_cagr_percentage_points,

    ROUND(p.final_value - b.final_value, 2)
        AS excess_final_value_usd,

    ROUND(p.sharpe_ratio - b.sharpe_ratio, 4)
        AS sharpe_ratio_difference,

    CASE
        WHEN p.cagr > b.cagr
            THEN 'Outperformed'

        WHEN p.cagr < b.cagr
            THEN 'Underperformed'

        ELSE 'Matched Benchmark'

    END AS performance_status

FROM backtest_metrics p

CROSS JOIN benchmark b

ORDER BY excess_cagr_percentage_points DESC;


-- =====================================================
-- 10. MONTHLY COMPOUNDED PORTFOLIO RETURNS
-- Business question:
-- How did each portfolio perform month by month?
-- =====================================================

SELECT
    portfolio,

    YEAR(date) AS return_year,

    MONTH(date) AS return_month,

    COUNT(*) AS trading_days,

    ROUND(
        (
            EXP(SUM(LN(1 + daily_return))) - 1
        ) * 100,
        4
    ) AS monthly_return_pct,

    ROUND(SUM(transaction_cost), 2)
        AS monthly_transaction_cost

FROM backtest_daily

GROUP BY
    portfolio,
    YEAR(date),
    MONTH(date)

ORDER BY
    return_year,
    return_month,
    portfolio;


-- =====================================================
-- 11. ASSET DIVERSIFICATION OPPORTUNITIES
-- Business question:
-- Which asset pairs have the lowest historical correlation?
-- =====================================================

SELECT
    c.ticker_1,
    a1.sector AS sector_1,

    c.ticker_2,
    a2.sector AS sector_2,

    ROUND(c.correlation, 4)
        AS correlation_coefficient,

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

JOIN assets a1
    ON c.ticker_1 = a1.ticker

JOIN assets a2
    ON c.ticker_2 = a2.ticker

WHERE c.ticker_1 < c.ticker_2

ORDER BY c.correlation

LIMIT 15;


-- =====================================================
-- 12. HISTORICAL STRESS TEST RESILIENCE
-- Business question:
-- Which portfolios experienced smaller historical losses?
-- =====================================================

SELECT
    scenario,
    portfolio,

    ROUND(scenario_return * 100, 2)
        AS scenario_return_pct,

    ROUND(max_drawdown * 100, 2)
        AS maximum_drawdown_pct,

    ROUND(hypothetical_loss_usd, 2)
        AS hypothetical_loss_usd,

    DENSE_RANK() OVER (
        PARTITION BY scenario
        ORDER BY scenario_return DESC
    ) AS resilience_rank

FROM historical_stress_tests

ORDER BY
    scenario,
    resilience_rank;


-- =====================================================
-- 13. HYPOTHETICAL STRESS TEST SUMMARY
-- Business question:
-- Which portfolios are more resilient to assumed shocks?
-- =====================================================

SELECT
    portfolio,

    COUNT(*) AS scenarios_tested,

    ROUND(AVG(portfolio_impact) * 100, 2)
        AS average_scenario_impact_pct,

    ROUND(MIN(portfolio_impact) * 100, 2)
        AS worst_scenario_impact_pct,

    ROUND(MAX(portfolio_impact) * 100, 2)
        AS best_scenario_impact_pct,

    ROUND(MIN(profit_loss_usd), 2)
        AS worst_profit_loss_usd,

    ROUND(MIN(stressed_value), 2)
        AS minimum_stressed_value

FROM hypothetical_stress_tests

GROUP BY portfolio

ORDER BY worst_scenario_impact_pct DESC;


-- =====================================================
-- 14. TRANSACTION COST AND TURNOVER ANALYSIS
-- Business question:
-- How much did portfolio rebalancing affect performance?
-- =====================================================

SELECT
    portfolio,

    ROUND(total_transaction_cost, 2)
        AS direct_transaction_cost_usd,

    ROUND(total_turnover * 100, 2)
        AS cumulative_turnover_pct,

    ROUND(final_value_without_costs, 2)
        AS gross_final_value,

    ROUND(final_value, 2)
        AS net_final_value,

    ROUND(
        final_value_without_costs - final_value,
        2
    ) AS total_cost_impact_usd,

    ROUND(
        (
            final_value_without_costs - final_value
        ) * 100.0
        / NULLIF(final_value_without_costs, 0),
        4
    ) AS cost_drag_pct,

    ROUND(information_ratio, 4)
        AS information_ratio

FROM backtest_metrics

ORDER BY cost_drag_pct DESC;


-- =====================================================
-- 15. TOP MONTE CARLO SIMULATED PORTFOLIOS
-- Business question:
-- Which simulated allocations had the highest
-- estimated training-period Sharpe ratios?
-- =====================================================

WITH ranked_simulations AS (

    SELECT
        simulation_id,
        expected_return,
        expected_volatility,
        sharpe_ratio,

        ROW_NUMBER() OVER (
            ORDER BY
                sharpe_ratio DESC,
                simulation_id
        ) AS simulation_rank

    FROM portfolio_simulations

    WHERE sharpe_ratio IS NOT NULL

)

SELECT
    r.simulation_rank,
    r.simulation_id,

    ROUND(r.expected_return * 100, 2)
        AS expected_return_pct,

    ROUND(r.expected_volatility * 100, 2)
        AS expected_volatility_pct,

    ROUND(r.sharpe_ratio, 4)
        AS expected_sharpe_ratio,

    w.ticker,

    ROUND(w.weight * 100, 2)
        AS asset_weight_pct

FROM ranked_simulations r

JOIN simulation_weights w
    ON r.simulation_id = w.simulation_id

WHERE r.simulation_rank <= 5

ORDER BY
    r.simulation_rank,
    w.weight DESC;


-- =====================================================
-- END OF FINANCIAL ANALYTICS
-- =====================================================
