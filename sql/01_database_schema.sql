
-- =====================================================
-- QUANTEDGE
-- Multi-Asset Portfolio Analytics
-- and Financial Risk Intelligence
-- =====================================================

CREATE DATABASE IF NOT EXISTS quantedge
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE quantedge;


-- =====================================================
-- 1. ASSET MASTER TABLE
-- =====================================================

CREATE TABLE IF NOT EXISTS assets (
    ticker VARCHAR(10) PRIMARY KEY,
    sector VARCHAR(50) NOT NULL
);


-- =====================================================
-- 2. HISTORICAL MARKET PRICES
-- =====================================================

CREATE TABLE IF NOT EXISTS market_prices (
    date DATE NOT NULL,
    ticker VARCHAR(10) NOT NULL,

    open DECIMAL(20,8) NOT NULL,
    high DECIMAL(20,8) NOT NULL,
    low DECIMAL(20,8) NOT NULL,
    close DECIMAL(20,8) NOT NULL,
    adj_close DECIMAL(20,8) NOT NULL,

    volume BIGINT NOT NULL,

    daily_return DOUBLE,
    return_zscore DOUBLE,
    is_return_outlier BOOLEAN NOT NULL,

    PRIMARY KEY (ticker, date),

    FOREIGN KEY (ticker)
        REFERENCES assets(ticker),

    INDEX idx_market_date (date),

    CHECK (open > 0),
    CHECK (high > 0),
    CHECK (low > 0),
    CHECK (close > 0),
    CHECK (adj_close > 0),
    CHECK (volume >= 0),
    CHECK (high >= low),
    CHECK (high >= open),
    CHECK (high >= close),
    CHECK (low <= open),
    CHECK (low <= close)
);


-- =====================================================
-- 3. MACROECONOMIC INDICATOR MASTER
-- =====================================================

CREATE TABLE IF NOT EXISTS macro_indicators (
    series_id VARCHAR(30) PRIMARY KEY,
    indicator VARCHAR(100) NOT NULL,
    frequency VARCHAR(30) NOT NULL,
    unit VARCHAR(50) NOT NULL,
    source VARCHAR(50) NOT NULL
);


-- =====================================================
-- 4. MACROECONOMIC OBSERVATIONS
-- =====================================================

CREATE TABLE IF NOT EXISTS macroeconomic_data (
    date DATE NOT NULL,
    series_id VARCHAR(30) NOT NULL,
    value DOUBLE,
    is_missing_original BOOLEAN NOT NULL,
    data_status VARCHAR(20) NOT NULL,

    PRIMARY KEY (series_id, date),

    FOREIGN KEY (series_id)
        REFERENCES macro_indicators(series_id),

    INDEX idx_macro_date (date)
);


-- =====================================================
-- 5. ASSET FINANCIAL METRICS
-- =====================================================

CREATE TABLE IF NOT EXISTS asset_financial_metrics (
    ticker VARCHAR(10) PRIMARY KEY,

    observations INT,
    start_date DATE,
    end_date DATE,

    total_return DOUBLE,
    cagr DOUBLE,
    annual_return DOUBLE,
    annual_volatility DOUBLE,

    sharpe_ratio DOUBLE,
    sortino_ratio DOUBLE,
    max_drawdown DOUBLE,

    beta DOUBLE,
    alpha DOUBLE,

    var_95_daily DOUBLE,
    cvar_95_daily DOUBLE,

    win_rate DOUBLE,
    skewness DOUBLE,
    excess_kurtosis DOUBLE,
    calmar_ratio DOUBLE,
    sharpe_rank INT,

    FOREIGN KEY (ticker)
        REFERENCES assets(ticker)
);


-- =====================================================
-- 6. DAILY FINANCIAL ANALYTICS
-- =====================================================

CREATE TABLE IF NOT EXISTS daily_financial_analytics (
    date DATE NOT NULL,
    ticker VARCHAR(10) NOT NULL,

    adj_close DOUBLE,
    daily_return DOUBLE,
    cumulative_return DOUBLE,
    drawdown DOUBLE,

    rolling_30d_volatility DOUBLE,
    rolling_90d_volatility DOUBLE,

    moving_average_50d DOUBLE,
    moving_average_200d DOUBLE,

    PRIMARY KEY (ticker, date),

    FOREIGN KEY (ticker, date)
        REFERENCES market_prices(ticker, date),

    INDEX idx_analytics_date (date)
);


-- =====================================================
-- 7. PORTFOLIO MASTER TABLE
-- =====================================================

CREATE TABLE IF NOT EXISTS portfolios (
    portfolio VARCHAR(50) PRIMARY KEY,
    strategy VARCHAR(255) NOT NULL
);


-- =====================================================
-- 8. PORTFOLIO ASSET ALLOCATION
-- =====================================================

CREATE TABLE IF NOT EXISTS portfolio_weights (
    portfolio VARCHAR(50) NOT NULL,
    ticker VARCHAR(10) NOT NULL,

    weight DOUBLE NOT NULL,
    initial_allocation_usd DECIMAL(18,4),
    risk_contribution DOUBLE,
    risk_contribution_share DOUBLE,

    PRIMARY KEY (portfolio, ticker),

    FOREIGN KEY (portfolio)
        REFERENCES portfolios(portfolio),

    FOREIGN KEY (ticker)
        REFERENCES assets(ticker),

    CHECK (weight >= 0),
    CHECK (weight <= 1)
);


-- =====================================================
-- VERIFY DATABASE CREATION
-- =====================================================

SHOW DATABASES;

SHOW TABLES;
