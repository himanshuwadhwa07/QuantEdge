
-- =====================================================
-- QUANTEDGE
-- Advanced Financial Analytics Schema
-- =====================================================

USE quantedge;


-- =====================================================
-- 1. PORTFOLIO TRAINING METRICS
-- =====================================================

CREATE TABLE IF NOT EXISTS portfolio_training_metrics (
    portfolio VARCHAR(50) PRIMARY KEY,

    expected_annual_return DOUBLE,
    expected_annual_volatility DOUBLE,
    expected_sharpe_ratio DOUBLE,

    number_of_holdings INT,
    maximum_asset_weight DOUBLE,

    FOREIGN KEY (portfolio)
        REFERENCES portfolios(portfolio)
);


-- =====================================================
-- 2. OUT-OF-SAMPLE PORTFOLIO METRICS
-- =====================================================

CREATE TABLE IF NOT EXISTS portfolio_test_metrics (
    portfolio VARCHAR(50) PRIMARY KEY,

    start_date DATE,
    end_date DATE,
    observations INT,

    initial_value DECIMAL(20,4),
    final_value DECIMAL(20,4),

    total_return DOUBLE,
    cagr DOUBLE,
    annual_return DOUBLE,
    annual_volatility DOUBLE,

    sharpe_ratio DOUBLE,
    sortino_ratio DOUBLE,
    max_drawdown DOUBLE,

    var_95_daily DOUBLE,
    cvar_95_daily DOUBLE,

    beta DOUBLE,
    alpha DOUBLE,
    win_rate DOUBLE,

    FOREIGN KEY (portfolio)
        REFERENCES portfolios(portfolio)
);


-- =====================================================
-- 3. MONTE CARLO SIMULATIONS
-- =====================================================

CREATE TABLE IF NOT EXISTS portfolio_simulations (
    simulation_id INT PRIMARY KEY,

    expected_return DOUBLE NOT NULL,
    expected_volatility DOUBLE NOT NULL,
    sharpe_ratio DOUBLE,

    INDEX idx_simulation_sharpe (sharpe_ratio),
    INDEX idx_simulation_risk (expected_volatility),

    CHECK (expected_volatility >= 0)
);


-- =====================================================
-- 4. SIMULATED PORTFOLIO WEIGHTS
-- =====================================================

CREATE TABLE IF NOT EXISTS simulation_weights (
    simulation_id INT NOT NULL,
    ticker VARCHAR(10) NOT NULL,

    weight DOUBLE NOT NULL,

    PRIMARY KEY (simulation_id, ticker),

    FOREIGN KEY (simulation_id)
        REFERENCES portfolio_simulations(simulation_id),

    FOREIGN KEY (ticker)
        REFERENCES assets(ticker),

    INDEX idx_simulation_ticker (ticker),

    CHECK (weight >= 0),
    CHECK (weight <= 0.2500001)
);


-- =====================================================
-- 5. EFFICIENT FRONTIER
-- =====================================================

CREATE TABLE IF NOT EXISTS efficient_frontier (
    frontier_id INT AUTO_INCREMENT PRIMARY KEY,

    expected_return DOUBLE NOT NULL,
    expected_volatility DOUBLE NOT NULL,
    sharpe_ratio DOUBLE,

    CHECK (expected_volatility >= 0)
);


-- =====================================================
-- 6. DAILY PORTFOLIO PERFORMANCE
-- =====================================================

CREATE TABLE IF NOT EXISTS portfolio_daily_performance (
    date DATE NOT NULL,
    portfolio VARCHAR(50) NOT NULL,

    daily_return DOUBLE,
    portfolio_value DECIMAL(20,4),
    cumulative_return DOUBLE,
    drawdown DOUBLE,

    PRIMARY KEY (portfolio, date),

    FOREIGN KEY (portfolio)
        REFERENCES portfolios(portfolio),

    INDEX idx_portfolio_performance_date (date),

    CHECK (portfolio_value > 0)
);


-- =====================================================
-- 7. MONTHLY REBALANCED BACKTEST METRICS
-- =====================================================

CREATE TABLE IF NOT EXISTS backtest_metrics (
    portfolio VARCHAR(50) PRIMARY KEY,

    final_value DECIMAL(20,4),

    total_return DOUBLE,
    cagr DOUBLE,
    annual_return DOUBLE,
    annual_volatility DOUBLE,

    sharpe_ratio DOUBLE,
    max_drawdown DOUBLE,

    var_95_daily DOUBLE,
    cvar_95_daily DOUBLE,

    total_transaction_cost DECIMAL(20,4),
    total_turnover DOUBLE,

    final_value_without_costs DECIMAL(20,4),
    transaction_cost_impact DECIMAL(20,4),

    annual_active_return DOUBLE,
    tracking_error DOUBLE,
    information_ratio DOUBLE,

    FOREIGN KEY (portfolio)
        REFERENCES portfolios(portfolio)
);


-- =====================================================
-- 8. DAILY BACKTEST OBSERVATIONS
-- =====================================================

CREATE TABLE IF NOT EXISTS backtest_daily (
    date DATE NOT NULL,
    portfolio VARCHAR(50) NOT NULL,

    portfolio_value DECIMAL(20,4),
    daily_return DOUBLE,

    transaction_cost DECIMAL(20,4),
    turnover DOUBLE,

    cumulative_return DOUBLE,
    drawdown DOUBLE,

    rolling_90d_sharpe DOUBLE,

    PRIMARY KEY (portfolio, date),

    FOREIGN KEY (portfolio)
        REFERENCES portfolios(portfolio),

    INDEX idx_backtest_date (date),

    CHECK (portfolio_value > 0),
    CHECK (transaction_cost >= 0)
);


-- =====================================================
-- 9. HISTORICAL STRESS TESTS
-- =====================================================

CREATE TABLE IF NOT EXISTS historical_stress_tests (
    scenario VARCHAR(100) NOT NULL,
    portfolio VARCHAR(50) NOT NULL,

    start_date DATE,
    end_date DATE,

    scenario_return DOUBLE,
    max_drawdown DOUBLE,

    final_value DECIMAL(20,4),
    hypothetical_loss_usd DECIMAL(20,4),

    PRIMARY KEY (scenario, portfolio),

    FOREIGN KEY (portfolio)
        REFERENCES portfolios(portfolio)
);


-- =====================================================
-- 10. HYPOTHETICAL STRESS TESTS
-- =====================================================

CREATE TABLE IF NOT EXISTS hypothetical_stress_tests (
    scenario VARCHAR(100) NOT NULL,
    portfolio VARCHAR(50) NOT NULL,

    portfolio_impact DOUBLE,
    profit_loss_usd DECIMAL(20,4),
    stressed_value DECIMAL(20,4),

    PRIMARY KEY (scenario, portfolio),

    FOREIGN KEY (portfolio)
        REFERENCES portfolios(portfolio)
);


-- =====================================================
-- 11. STRESS SCENARIO ASSUMPTIONS
-- =====================================================

CREATE TABLE IF NOT EXISTS stress_scenario_assumptions (
    scenario VARCHAR(100) NOT NULL,
    ticker VARCHAR(10) NOT NULL,

    assumed_shock DOUBLE NOT NULL,

    PRIMARY KEY (scenario, ticker),

    FOREIGN KEY (ticker)
        REFERENCES assets(ticker),

    CHECK (assumed_shock >= -1)
);


-- =====================================================
-- 12. ASSET CORRELATION MATRIX
-- =====================================================

CREATE TABLE IF NOT EXISTS asset_correlations (
    ticker_1 VARCHAR(10) NOT NULL,
    ticker_2 VARCHAR(10) NOT NULL,

    correlation DOUBLE NOT NULL,

    PRIMARY KEY (ticker_1, ticker_2),

    FOREIGN KEY (ticker_1)
        REFERENCES assets(ticker),

    FOREIGN KEY (ticker_2)
        REFERENCES assets(ticker),

    CHECK (
        correlation BETWEEN -1.0000001
        AND 1.0000001
    )
);


-- =====================================================
-- 13. ANNUALISED COVARIANCE MATRIX
-- =====================================================

CREATE TABLE IF NOT EXISTS asset_covariances (
    ticker_1 VARCHAR(10) NOT NULL,
    ticker_2 VARCHAR(10) NOT NULL,

    annual_covariance DOUBLE NOT NULL,

    PRIMARY KEY (ticker_1, ticker_2),

    FOREIGN KEY (ticker_1)
        REFERENCES assets(ticker),

    FOREIGN KEY (ticker_2)
        REFERENCES assets(ticker)
);


-- =====================================================
-- 14. ANNUAL ASSET PERFORMANCE
-- =====================================================

CREATE TABLE IF NOT EXISTS annual_asset_returns (
    year SMALLINT NOT NULL,
    ticker VARCHAR(10) NOT NULL,

    annual_return DOUBLE,

    PRIMARY KEY (year, ticker),

    FOREIGN KEY (ticker)
        REFERENCES assets(ticker)
);


-- =====================================================
-- DATABASE VERIFICATION
-- =====================================================

SHOW TABLES;

SELECT COUNT(*) AS total_tables
FROM information_schema.tables
WHERE table_schema = 'quantedge'
AND table_type = 'BASE TABLE';
