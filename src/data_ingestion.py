
import time
from pathlib import Path

import numpy as np
import pandas as pd

from database_connection import get_connection


# =====================================================
# QUANTEDGE - AUTOMATED ETL PIPELINE
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"

BATCH_SIZE = 2000

EXPECTED_TABLES = 22


# =====================================================
# 1. DATA EXTRACTION
# =====================================================

def read_csv(filename, folder=PROCESSED_DIR):

    path = folder / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Required file not found: {path}"
        )

    df = pd.read_csv(path)

    if df.empty:
        raise ValueError(
            f"Dataset is empty: {filename}"
        )

    print(
        f"Extracted: {filename:<38}"
        f"{len(df):>10,} rows"
    )

    return df


# =====================================================
# 2. DATA TYPE CONVERSION
# =====================================================

def convert_value(value):

    if pd.isna(value):
        return None

    if isinstance(value, np.generic):
        value = value.item()

    if isinstance(value, float):
        if not np.isfinite(value):
            raise ValueError(
                "Infinite numerical value detected."
            )

    if isinstance(value, bool):
        return int(value)

    if isinstance(value, pd.Timestamp):
        return value.date()

    return value


def convert_boolean(series):

    converted = (
        series.astype(str)
        .str.strip()
        .str.lower()
        .map({
            "true": 1,
            "false": 0,
            "1": 1,
            "0": 0,
            "1.0": 1,
            "0.0": 0
        })
    )

    if converted.isna().any():
        raise ValueError(
            f"Invalid boolean values in {series.name}"
        )

    return converted.astype(int)


# =====================================================
# 3. DATA TRANSFORMATION
# =====================================================

def prepare_datasets():

    print("\n" + "=" * 70)
    print("STAGE 1 - DATA EXTRACTION")
    print("=" * 70)

    market = read_csv("cleaned_market_data.csv")
    macro = read_csv("cleaned_macro_data.csv")

    asset_metrics = read_csv(
        "asset_financial_metrics.csv"
    )

    daily_analytics = read_csv(
        "daily_financial_analytics.csv"
    )

    weights = read_csv("portfolio_weights.csv")

    training = read_csv(
        "portfolio_training_metrics.csv"
    )

    testing = read_csv(
        "portfolio_test_metrics.csv"
    )

    simulations = read_csv(
        "portfolio_simulations.csv"
    )

    frontier = read_csv("efficient_frontier.csv")

    portfolio_daily = read_csv(
        "portfolio_daily_performance.csv"
    )

    backtest_metrics = read_csv(
        "backtest_metrics.csv"
    )

    backtest_daily = read_csv(
        "backtest_daily.csv"
    )

    historical_stress = read_csv(
        "historical_stress_tests.csv"
    )

    hypothetical_stress = read_csv(
        "hypothetical_stress_tests.csv"
    )

    stress_assumptions = read_csv(
        "stress_scenario_assumptions.csv",
        REPORTS_DIR
    )

    correlations = read_csv(
        "asset_correlation_matrix.csv"
    )

    covariances = read_csv(
        "annual_covariance_matrix.csv"
    )

    annual_returns = read_csv(
        "annual_asset_returns.csv",
        REPORTS_DIR
    )

    print("\n" + "=" * 70)
    print("STAGE 2 - DATA TRANSFORMATION")
    print("=" * 70)

    datasets = {}

    # -------------------------------------------------
    # Asset master table
    # -------------------------------------------------

    datasets["assets"] = (
        market[["ticker", "sector"]]
        .drop_duplicates()
        .sort_values("ticker")
        .reset_index(drop=True)
    )

    # -------------------------------------------------
    # Market price records
    # -------------------------------------------------

    market["is_return_outlier"] = convert_boolean(
        market["is_return_outlier"]
    )

    datasets["market_prices"] = market.drop(
        columns=["sector"]
    )

    # -------------------------------------------------
    # Macroeconomic indicator master
    # -------------------------------------------------

    datasets["macro_indicators"] = (
        macro[
            [
                "series_id",
                "indicator",
                "frequency",
                "unit",
                "source"
            ]
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    # -------------------------------------------------
    # Macroeconomic observations
    # -------------------------------------------------

    macro["is_missing_original"] = convert_boolean(
        macro["is_missing_original"]
    )

    datasets["macroeconomic_data"] = macro[
        [
            "date",
            "series_id",
            "value",
            "is_missing_original",
            "data_status"
        ]
    ].copy()

    # -------------------------------------------------
    # Asset-level financial analytics
    # -------------------------------------------------

    datasets["asset_financial_metrics"] = (
        asset_metrics.drop(columns=["sector"])
    )

    datasets["daily_financial_analytics"] = (
        daily_analytics
    )

    # -------------------------------------------------
    # Portfolio master table
    # -------------------------------------------------

    portfolio_names = sorted(
        weights["portfolio"].unique()
    )

    def describe_strategy(name):

        name_lower = name.lower()

        if "equal" in name_lower:
            return (
                "Equal allocation across all assets"
            )

        if "variance" in name_lower:
            return (
                "Minimum variance portfolio optimisation"
            )

        if "sharpe" in name_lower:
            return (
                "Maximum Sharpe ratio optimisation"
            )

        if "parity" in name_lower:
            return (
                "Approximate equal risk contribution"
            )

        if "defensive" in name_lower:
            return (
                "Defensive multi-asset allocation"
            )

        if "spy" in name_lower or "benchmark" in name_lower:
            return (
                "S&P 500 ETF benchmark"
            )

        return "Multi-asset portfolio strategy"

    datasets["portfolios"] = pd.DataFrame({
        "portfolio": portfolio_names,
        "strategy": [
            describe_strategy(name)
            for name in portfolio_names
        ]
    })

    # -------------------------------------------------
    # Portfolio allocation and performance
    # -------------------------------------------------

    datasets["portfolio_weights"] = weights

    datasets["portfolio_training_metrics"] = training

    datasets["portfolio_test_metrics"] = testing

    # -------------------------------------------------
    # Monte Carlo simulation metrics
    # -------------------------------------------------

    datasets["portfolio_simulations"] = simulations[
        [
            "simulation_id",
            "expected_return",
            "expected_volatility",
            "sharpe_ratio"
        ]
    ].copy()

    # -------------------------------------------------
    # Normalise simulation weights
    # Wide format to relational long format
    # -------------------------------------------------

    weight_columns = [
        column
        for column in simulations.columns
        if column.startswith("weight_")
    ]

    simulation_weights = simulations.melt(
        id_vars=["simulation_id"],
        value_vars=weight_columns,
        var_name="ticker",
        value_name="weight"
    )

    simulation_weights["ticker"] = (
        simulation_weights["ticker"]
        .str.replace("weight_", "", regex=False)
    )

    datasets["simulation_weights"] = (
        simulation_weights
        .sort_values(["simulation_id", "ticker"])
        .reset_index(drop=True)
    )

    print(
        "Normalised simulation weights:",
        f"{len(simulation_weights):,}"
    )

    # -------------------------------------------------
    # Efficient frontier
    # -------------------------------------------------

    frontier = frontier.copy()

    frontier.insert(
        0,
        "frontier_id",
        range(1, len(frontier) + 1)
    )

    datasets["efficient_frontier"] = frontier

    # -------------------------------------------------
    # Portfolio performance and backtesting
    # -------------------------------------------------

    datasets["portfolio_daily_performance"] = (
        portfolio_daily
    )

    datasets["backtest_metrics"] = backtest_metrics

    datasets["backtest_daily"] = backtest_daily

    # -------------------------------------------------
    # Stress testing
    # -------------------------------------------------

    datasets["historical_stress_tests"] = (
        historical_stress
    )

    datasets["hypothetical_stress_tests"] = (
        hypothetical_stress
    )

    datasets["stress_scenario_assumptions"] = (
        stress_assumptions.drop(columns=["sector"])
    )

    # -------------------------------------------------
    # Normalise correlation matrix
    # -------------------------------------------------

    correlation_long = correlations.melt(
        id_vars=["ticker"],
        var_name="ticker_2",
        value_name="correlation"
    )

    correlation_long = correlation_long.rename(
        columns={"ticker": "ticker_1"}
    )

    datasets["asset_correlations"] = correlation_long

    # -------------------------------------------------
    # Normalise covariance matrix
    # -------------------------------------------------

    covariance_long = covariances.melt(
        id_vars=["ticker"],
        var_name="ticker_2",
        value_name="annual_covariance"
    )

    covariance_long = covariance_long.rename(
        columns={"ticker": "ticker_1"}
    )

    datasets["asset_covariances"] = covariance_long

    # -------------------------------------------------
    # Normalise annual asset returns
    # -------------------------------------------------

    annual_returns_long = annual_returns.melt(
        id_vars=["year"],
        var_name="ticker",
        value_name="annual_return"
    )

    datasets["annual_asset_returns"] = (
        annual_returns_long
    )

    # -------------------------------------------------
    # Standardise date columns
    # -------------------------------------------------

    date_columns = [
        "date",
        "start_date",
        "end_date"
    ]

    for table, df in datasets.items():

        for column in date_columns:

            if column in df.columns:

                df[column] = pd.to_datetime(
                    df[column],
                    errors="raise"
                ).dt.date

    print("All dataset transformations completed.")

    return datasets


# =====================================================
# 4. PRE-INGESTION DATA VALIDATION
# =====================================================

def validate_datasets(datasets):

    print("\n" + "=" * 70)
    print("STAGE 3 - PRE-INGESTION VALIDATION")
    print("=" * 70)

    if len(datasets) != EXPECTED_TABLES:
        raise ValueError(
            "Incorrect number of prepared tables."
        )

    primary_keys = {
        "assets": ["ticker"],

        "market_prices": [
            "ticker", "date"
        ],

        "macro_indicators": [
            "series_id"
        ],

        "macroeconomic_data": [
            "series_id", "date"
        ],

        "asset_financial_metrics": [
            "ticker"
        ],

        "daily_financial_analytics": [
            "ticker", "date"
        ],

        "portfolios": [
            "portfolio"
        ],

        "portfolio_weights": [
            "portfolio", "ticker"
        ],

        "portfolio_training_metrics": [
            "portfolio"
        ],

        "portfolio_test_metrics": [
            "portfolio"
        ],

        "portfolio_simulations": [
            "simulation_id"
        ],

        "simulation_weights": [
            "simulation_id", "ticker"
        ],

        "efficient_frontier": [
            "frontier_id"
        ],

        "portfolio_daily_performance": [
            "portfolio", "date"
        ],

        "backtest_metrics": [
            "portfolio"
        ],

        "backtest_daily": [
            "portfolio", "date"
        ],

        "historical_stress_tests": [
            "scenario", "portfolio"
        ],

        "hypothetical_stress_tests": [
            "scenario", "portfolio"
        ],

        "stress_scenario_assumptions": [
            "scenario", "ticker"
        ],

        "asset_correlations": [
            "ticker_1", "ticker_2"
        ],

        "asset_covariances": [
            "ticker_1", "ticker_2"
        ],

        "annual_asset_returns": [
            "year", "ticker"
        ]
    }

    for table, keys in primary_keys.items():

        df = datasets[table]

        if df.empty:
            raise ValueError(
                f"Empty dataset: {table}"
            )

        if df[keys].isna().any().any():
            raise ValueError(
                f"Missing primary key in {table}"
            )

        duplicate_count = df.duplicated(
            subset=keys
        ).sum()

        if duplicate_count > 0:
            raise ValueError(
                f"{table}: {duplicate_count} "
                "duplicate primary keys"
            )

        print(
            f"Validated: {table:<35}"
            f"{len(df):>10,} rows"
        )

    # -------------------------------------------------
    # Validate portfolio allocations
    # -------------------------------------------------

    portfolio_weights = datasets[
        "portfolio_weights"
    ]

    weight_sums = (
        portfolio_weights
        .groupby("portfolio")["weight"]
        .sum()
    )

    if not np.allclose(
        weight_sums.values,
        1.0,
        atol=1e-6,
        rtol=0
    ):
        raise ValueError(
            "Portfolio weights do not sum to 100%."
        )

    print("\nPortfolio weight validation: PASSED")

    # -------------------------------------------------
    # Validate Monte Carlo allocations
    # -------------------------------------------------

    simulation_weights = datasets[
        "simulation_weights"
    ]

    simulation_sums = (
        simulation_weights
        .groupby("simulation_id")["weight"]
        .sum()
    )

    if not np.allclose(
        simulation_sums.values,
        1.0,
        atol=1e-6,
        rtol=0
    ):
        raise ValueError(
            "Simulation weights do not sum to 100%."
        )

    if simulation_weights["weight"].isna().any():
        raise ValueError(
            "Missing simulation weights detected."
        )

    if (
        simulation_weights["weight"] < 0
    ).any():
        raise ValueError(
            "Negative simulation weights detected."
        )

    if (
        simulation_weights["weight"] > 0.2500001
    ).any():
        raise ValueError(
            "Simulation weight exceeds 25% limit."
        )

    expected_assets = len(datasets["assets"])

    simulation_counts = (
        simulation_weights
        .groupby("simulation_id")["ticker"]
        .count()
    )

    if not (
        simulation_counts == expected_assets
    ).all():
        raise ValueError(
            "Incomplete simulation asset allocations."
        )

    print("Simulation weight validation: PASSED")

    # -------------------------------------------------
    # Validate foreign key relationships
    # -------------------------------------------------

    valid_tickers = set(
        datasets["assets"]["ticker"]
    )

    valid_portfolios = set(
        datasets["portfolios"]["portfolio"]
    )

    valid_series = set(
        datasets["macro_indicators"]["series_id"]
    )

    for table, df in datasets.items():

        for column in [
            "ticker", "ticker_1", "ticker_2"
        ]:

            if column in df.columns:

                unknown = (
                    set(df[column].dropna())
                    - valid_tickers
                )

                if unknown:
                    raise ValueError(
                        f"Unknown assets in {table}: "
                        f"{unknown}"
                    )

        if "portfolio" in df.columns:

            unknown = (
                set(df["portfolio"].dropna())
                - valid_portfolios
            )

            if unknown:
                raise ValueError(
                    f"Unknown portfolios in {table}: "
                    f"{unknown}"
                )

        if "series_id" in df.columns:

            unknown = (
                set(df["series_id"].dropna())
                - valid_series
            )

            if unknown:
                raise ValueError(
                    f"Unknown macro series in {table}: "
                    f"{unknown}"
                )

    print("Foreign key validation: PASSED")

    print("\nAll pre-ingestion checks passed.")


# =====================================================
# 5. DATABASE SCHEMA VALIDATION
# =====================================================

def validate_database_schema(cursor, datasets):

    cursor.execute("SHOW TABLES")

    existing_tables = {
        row[0]
        for row in cursor.fetchall()
    }

    missing_tables = (
        set(datasets.keys()) - existing_tables
    )

    if missing_tables:
        raise ValueError(
            f"Missing SQL tables: {missing_tables}"
        )

    for table, df in datasets.items():

        cursor.execute(
            f"SHOW COLUMNS FROM `{table}`"
        )

        database_columns = {
            row[0]
            for row in cursor.fetchall()
        }

        source_columns = set(df.columns)

        if source_columns != database_columns:

            extra = (
                source_columns - database_columns
            )

            missing = (
                database_columns - source_columns
            )

            raise ValueError(
                f"Column mismatch in {table}. "
                f"Extra CSV columns: {extra}. "
                f"Missing CSV columns: {missing}."
            )

    print("Database schema validation: PASSED")


# =====================================================
# 6. SAFE DATABASE REFRESH
# =====================================================

def clear_existing_data(cursor, datasets):

    print("\nPreparing database for fresh ingestion...")

    # Reverse dependency order ensures that
    # child records are deleted before parent records.

    for table in reversed(list(datasets.keys())):

        cursor.execute(
            f"DELETE FROM `{table}`"
        )

    print("Existing table records cleared.")


# =====================================================
# 7. BATCH INSERTION
# =====================================================

def insert_dataframe(cursor, table, df):

    columns = list(df.columns)

    column_sql = ", ".join(
        f"`{column}`"
        for column in columns
    )

    placeholders = ", ".join(
        ["%s"] * len(columns)
    )

    query = (
        f"INSERT INTO `{table}` "
        f"({column_sql}) "
        f"VALUES ({placeholders})"
    )

    inserted = 0
    batch = []

    for row in df.itertuples(
        index=False,
        name=None
    ):

        converted_row = tuple(
            convert_value(value)
            for value in row
        )

        batch.append(converted_row)

        if len(batch) >= BATCH_SIZE:

            cursor.executemany(query, batch)

            inserted += len(batch)

            batch = []

    if batch:

        cursor.executemany(query, batch)

        inserted += len(batch)

    print(
        f"Loaded: {table:<35}"
        f"{inserted:>10,} rows"
    )

    return inserted


# =====================================================
# 8. POST-INGESTION RECONCILIATION
# =====================================================

def reconcile_database(cursor, datasets):

    print("\n" + "=" * 70)
    print("STAGE 5 - DATABASE RECONCILIATION")
    print("=" * 70)

    reconciliation = []

    for table, df in datasets.items():

        cursor.execute(
            f"SELECT COUNT(*) FROM `{table}`"
        )

        database_count = cursor.fetchone()[0]

        source_count = len(df)

        difference = database_count - source_count

        status = (
            "PASS"
            if difference == 0
            else "FAIL"
        )

        reconciliation.append({
            "table_name": table,
            "source_records": source_count,
            "database_records": database_count,
            "difference": difference,
            "status": status
        })

        print(
            f"{table:<35}"
            f"{database_count:>10,}  "
            f"{status}"
        )

        if difference != 0:
            raise RuntimeError(
                f"Row count mismatch in {table}"
            )

    # -------------------------------------------------
    # SQL portfolio allocation reconciliation
    # -------------------------------------------------

    cursor.execute("""
        SELECT
            portfolio,
            SUM(weight) AS total_weight
        FROM portfolio_weights
        GROUP BY portfolio
        HAVING ABS(SUM(weight) - 1.0) > 0.000001
    """)

    invalid_portfolios = cursor.fetchall()

    if invalid_portfolios:
        raise RuntimeError(
            "SQL portfolio weight validation failed."
        )

    # -------------------------------------------------
    # SQL simulation allocation reconciliation
    # -------------------------------------------------

    cursor.execute("""
        SELECT simulation_id
        FROM simulation_weights
        GROUP BY simulation_id
        HAVING ABS(SUM(weight) - 1.0) > 0.000001
    """)

    invalid_simulations = cursor.fetchall()

    if invalid_simulations:
        raise RuntimeError(
            "SQL simulation weight validation failed."
        )

    # -------------------------------------------------
    # Reconcile missing macroeconomic observations
    # -------------------------------------------------

    cursor.execute("""
        SELECT COUNT(*)
        FROM macroeconomic_data
        WHERE value IS NULL
    """)

    sql_missing = cursor.fetchone()[0]

    source_missing = int(
        datasets["macroeconomic_data"]
        ["value"].isna().sum()
    )

    if sql_missing != source_missing:
        raise RuntimeError(
            "Missing macro observation count mismatch."
        )

    print("\nSQL portfolio allocation checks: PASSED")
    print("SQL simulation allocation checks: PASSED")
    print("Missing macro observations:", sql_missing)

    print("All database reconciliation checks passed.")

    return pd.DataFrame(reconciliation)


# =====================================================
# 9. MAIN ETL EXECUTION
# =====================================================

def run_etl():

    start_time = time.perf_counter()

    connection = None
    cursor = None

    total_inserted = 0

    committed = False

    print("\n" + "=" * 70)
    print("QUANTEDGE - AUTOMATED FINANCIAL DATA ETL")
    print("=" * 70)

    try:

        datasets = prepare_datasets()

        validate_datasets(datasets)

        connection = get_connection()

        cursor = connection.cursor()

        print("\nMySQL connection established.")

        validate_database_schema(
            cursor,
            datasets
        )

        # -------------------------------------------------
        # Begin atomic database refresh
        # -------------------------------------------------

        if connection.in_transaction:
            connection.rollback()

        connection.start_transaction()

        clear_existing_data(
            cursor,
            datasets
        )

        print("\n" + "=" * 70)
        print("STAGE 4 - MYSQL DATA INGESTION")
        print("=" * 70)

        for table, df in datasets.items():

            inserted = insert_dataframe(
                cursor,
                table,
                df
            )

            total_inserted += inserted

        reconciliation = reconcile_database(
            cursor,
            datasets
        )

        # Commit only after all checks pass.

        connection.commit()

        committed = True

        print("\nDatabase transaction committed.")

        # -------------------------------------------------
        # Save reconciliation report
        # -------------------------------------------------

        REPORTS_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        report_path = (
            REPORTS_DIR
            / "database_reconciliation.csv"
        )

        reconciliation.to_csv(
            report_path,
            index=False
        )

        elapsed_time = (
            time.perf_counter() - start_time
        )

        print("\n" + "=" * 70)
        print("ETL PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 70)

        print(
            "Total tables populated:",
            len(datasets)
        )

        print(
            "Total records inserted:",
            f"{total_inserted:,}"
        )

        print(
            "Execution time:",
            f"{elapsed_time:.2f} seconds"
        )

        print("Database reconciliation: PASSED")

        print(
            "Reconciliation report:",
            report_path
        )

        print("=" * 70)

    except Exception as error:

        if connection is not None and not committed:

            connection.rollback()

            print(
                "\nDatabase transaction rolled back."
            )

        if committed:

            print(
                "\nDatabase load was committed, "
                "but a subsequent operation failed."
            )

        print("\nETL PIPELINE FAILED")
        print("Error:", error)

        raise

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            if connection.is_connected():
                connection.close()

        print("\nDatabase connection closed.")


if __name__ == "__main__":
    run_etl()
