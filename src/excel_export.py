
from pathlib import Path
from datetime import datetime

import pandas as pd

from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment
)

from openpyxl.worksheet.table import (
    Table,
    TableStyleInfo
)

from openpyxl.utils import get_column_letter

from database_connection import get_connection


# =====================================================
# QUANTEDGE - EXCEL EXPORT ENGINE
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

EXCEL_DIR = BASE_DIR / "excel"

EXCEL_DIR.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUT_FILE = (
    EXCEL_DIR
    / "QuantEdge_Financial_Dashboard.xlsx"
)


# =====================================================
# 1. DATABASE VIEW CONFIGURATION
# =====================================================

VIEWS = {
    "Asset_Data": "vw_asset_overview",
    "Market_Data": "vw_market_daily",
    "Sector_Data": "vw_sector_performance",
    "Macro_Data": "vw_macro_dashboard",
    "Portfolio_Data": "vw_portfolio_overview",
    "Allocation_Data": "vw_portfolio_allocation",
    "Exposure_Data": "vw_sector_exposure",
    "Portfolio_Timeseries": "vw_portfolio_timeseries",
    "Monthly_Returns": "vw_monthly_returns",
    "Benchmark_Data": "vw_benchmark_comparison",
    "Stress_Data": "vw_stress_test_dashboard",
    "Correlation_Data": "vw_correlation_dashboard",
    "Efficient_Frontier": "vw_efficient_frontier",
    "Annual_Returns": "vw_annual_returns",
    "Quality_Data": "vw_data_quality"
}


# =====================================================
# 2. DASHBOARD COLOUR PALETTE
# =====================================================

NAVY = "0B1424"
TEAL = "0D9488"
WHITE = "FFFFFF"
LIGHT_GREY = "E2E8F0"
DARK_GREY = "334155"


# =====================================================
# 3. EXCEL NUMBER FORMATS
# =====================================================

PERCENT_FORMAT = "0.00%;[Red](0.00%);0.00%"

CURRENCY_FORMAT = '$#,##0.00;[Red]($#,##0.00)'

NUMBER_FORMAT = '#,##0.00'

INTEGER_FORMAT = '#,##0'

RATIO_FORMAT = '0.0000'

DATE_FORMAT = 'dd-mmm-yyyy'


# =====================================================
# 4. DATA EXTRACTION
# =====================================================

def extract_view(connection, view_name):

    cursor = connection.cursor()

    try:

        cursor.execute(
            f"SELECT * FROM `{view_name}`"
        )

        records = cursor.fetchall()

        columns = [
            description[0]
            for description in cursor.description
        ]

        df = pd.DataFrame(
            records,
            columns=columns
        )

        return df

    finally:

        cursor.close()


# =====================================================
# 5. FINANCIAL COLUMN FORMATTING
# =====================================================

def get_number_format(column):

    column = column.lower()

    if column in [
        "date",
        "start_date",
        "end_date",
        "backtest_start_date",
        "backtest_end_date",
        "month_start"
    ]:
        return DATE_FORMAT

    if (
        "ratio" in column
        or "correlation" == column
        or column == "beta"
        or column == "skewness"
        or column == "excess_kurtosis"
        or column == "return_zscore"
        or column == "annual_covariance"
    ):
        return RATIO_FORMAT

    if (
        "usd" in column
        or column.endswith("_value")
        or column in [
            "final_value_without_costs",
            "portfolio_final_value",
            "benchmark_final_value",
            "transaction_cost",
            "total_transaction_cost",
            "transaction_cost_impact",
            "monthly_transaction_cost",
            "excess_final_value",
            "open",
            "high",
            "low",
            "close",
            "adj_close",
            "moving_average_50d",
            "moving_average_200d"
        ]
    ):
        return CURRENCY_FORMAT

    if (
        "return" in column
        or "volatility" in column
        or "drawdown" in column
        or "weight" in column
        or "cagr" in column
        or "var_95" in column
        or "cvar_95" in column
        or "win_rate" in column
        or "turnover" in column
        or "tracking_error" in column
        or column in [
            "alpha",
            "scenario_impact",
            "risk_contribution_share",
            "sector_risk_contribution"
        ]
    ) and not (
        "rank" in column
        or "category" in column
        or "status" in column
        or "outlier" in column
        or "year" in column
        or "month" in column
    ):
        return PERCENT_FORMAT

    if column in [
        "volume",
        "observations",
        "number_of_assets",
        "number_of_holdings",
        "active_holdings",
        "trading_days",
        "metric_value",
        "point_id"
    ]:
        return INTEGER_FORMAT

    if column == "value":
        return NUMBER_FORMAT

    return None


# =====================================================
# 6. FORMAT DATA WORKSHEETS
# =====================================================

def format_worksheet(worksheet, df, sheet_name):

    worksheet.freeze_panes = "A2"

    worksheet.sheet_view.showGridLines = False

    worksheet.sheet_properties.tabColor = TEAL

    # Header formatting

    for cell in worksheet[1]:

        cell.font = Font(
            name="Calibri",
            bold=True,
            color=WHITE,
            size=11
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor=NAVY
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    worksheet.row_dimensions[1].height = 30

    # Create a structured Excel table

    last_column = get_column_letter(
        worksheet.max_column
    )

    table_reference = (
        f"A1:{last_column}{worksheet.max_row}"
    )

    excel_table = Table(
        displayName=f"tbl_{sheet_name}",
        ref=table_reference
    )

    excel_table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False
    )

    worksheet.add_table(excel_table)

    # Column widths and financial formats

    for column_index, column_name in enumerate(
        df.columns,
        start=1
    ):

        column_letter = get_column_letter(
            column_index
        )

        sample_values = (
            df[column_name]
            .dropna()
            .head(200)
            .astype(str)
        )

        sample_width = (
            sample_values.str.len().max()
            if not sample_values.empty
            else 0
        )

        width = max(
            len(column_name) + 3,
            int(sample_width) + 3,
            15
        )

        worksheet.column_dimensions[
            column_letter
        ].width = min(width, 45)

        number_format = get_number_format(
            column_name
        )

        if number_format:

            for row_index in range(
                2,
                worksheet.max_row + 1
            ):

                worksheet.cell(
                    row=row_index,
                    column=column_index
                ).number_format = number_format


# =====================================================
# 7. CREATE DASHBOARD FOUNDATION
# =====================================================

def create_dashboard(workbook):

    dashboard = workbook.create_sheet(
        "Dashboard",
        0
    )

    dashboard.sheet_view.showGridLines = False

    dashboard.sheet_properties.tabColor = NAVY

    for row in range(1, 46):

        dashboard.row_dimensions[row].height = 22

        for column in range(1, 17):

            cell = dashboard.cell(
                row=row,
                column=column
            )

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor=NAVY
            )

            cell.font = Font(
                name="Calibri",
                color=WHITE
            )

    for column in range(1, 17):

        dashboard.column_dimensions[
            get_column_letter(column)
        ].width = 12

    dashboard.merge_cells("B2:O3")

    dashboard["B2"] = "QUANTEDGE"

    dashboard["B2"].font = Font(
        name="Calibri",
        size=30,
        bold=True,
        color=WHITE
    )

    dashboard["B2"].alignment = Alignment(
        vertical="center"
    )

    dashboard.merge_cells("B4:O4")

    dashboard["B4"] = (
        "MULTI-ASSET PORTFOLIO ANALYTICS "
        "& FINANCIAL RISK INTELLIGENCE"
    )

    dashboard["B4"].font = Font(
        name="Calibri",
        size=12,
        color="5EEAD4"
    )

    dashboard.merge_cells("B6:O6")

    dashboard["B6"] = (
        "Historical Financial Analytics | "
        "MySQL Data Source"
    )

    dashboard["B6"].font = Font(
        size=11,
        color=LIGHT_GREY
    )

    dashboard.merge_cells("B44:O44")

    dashboard["B44"] = (
        "Data exported: "
        + datetime.now().strftime(
            "%d %B %Y, %H:%M"
        )
    )

    dashboard["B44"].font = Font(
        size=10,
        color=LIGHT_GREY
    )

    workbook.active = 0


# =====================================================
# 8. CREATE WORKBOOK DOCUMENTATION
# =====================================================

def create_documentation(workbook, export_summary):

    worksheet = workbook.create_sheet(
        "Documentation",
        1
    )

    worksheet.sheet_view.showGridLines = False

    worksheet.sheet_properties.tabColor = "64748B"

    worksheet.merge_cells("A1:D1")

    worksheet["A1"] = "QUANTEDGE - WORKBOOK GUIDE"

    worksheet["A1"].font = Font(
        size=18,
        bold=True,
        color=WHITE
    )

    worksheet["A1"].fill = PatternFill(
        fill_type="solid",
        fgColor=NAVY
    )

    worksheet.row_dimensions[1].height = 35

    information = [
        (
            "Project",
            "QuantEdge Financial Risk Intelligence"
        ),
        (
            "Database",
            "MySQL - quantedge"
        ),
        (
            "Market Data Source",
            "Yahoo Finance"
        ),
        (
            "Macroeconomic Source",
            "Federal Reserve Economic Data (FRED)"
        ),
        (
            "Benchmark",
            "SPY"
        ),
        (
            "Assumed Risk-Free Rate",
            "4% annually"
        ),
        (
            "Annual Trading Days",
            "252"
        ),
        (
            "Initial Portfolio Value",
            "$100,000"
        ),
        (
            "Rebalancing Frequency",
            "Monthly"
        ),
        (
            "Transaction Cost",
            "0.10% of gross traded notional"
        ),
        (
            "Training Period",
            "2020-2023"
        ),
        (
            "Out-of-Sample Period",
            "2024-2026"
        ),
        (
            "Missing Observations",
            "Preserved without artificial imputation"
        ),
        (
            "Annual Returns",
            "Incomplete years are partial-year returns"
        ),
        (
            "Data Refresh",
            "Regenerate source export using Python"
        ),
        (
            "Disclaimer",
            "Historical research; not investment advice"
        )
    ]

    for row_index, (label, value) in enumerate(
        information,
        start=3
    ):

        worksheet.cell(
            row=row_index,
            column=1,
            value=label
        ).font = Font(
            bold=True,
            color=DARK_GREY
        )

        worksheet.cell(
            row=row_index,
            column=2,
            value=value
        )

    start_row = len(information) + 6

    headers = [
        "Worksheet",
        "SQL View",
        "Records",
        "Status"
    ]

    for index, header in enumerate(
        headers,
        start=1
    ):

        cell = worksheet.cell(
            row=start_row,
            column=index,
            value=header
        )

        cell.font = Font(
            bold=True,
            color=WHITE
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor=TEAL
        )

    for row_index, item in enumerate(
        export_summary,
        start=start_row + 1
    ):

        for column_index, value in enumerate(
            item,
            start=1
        ):

            worksheet.cell(
                row=row_index,
                column=column_index,
                value=value
            )

    worksheet.column_dimensions["A"].width = 32
    worksheet.column_dimensions["B"].width = 55
    worksheet.column_dimensions["C"].width = 18
    worksheet.column_dimensions["D"].width = 18


# =====================================================
# 9. MAIN EXCEL EXPORT
# =====================================================

def export_to_excel():

    print("\n" + "=" * 70)
    print("QUANTEDGE - MYSQL TO EXCEL EXPORT")
    print("=" * 70)

    connection = None

    export_summary = []

    total_records = 0

    try:

        if OUTPUT_FILE.exists():

            raise FileExistsError(
                "Output workbook already exists. "
                "Rename or back it up before exporting."
            )

        connection = get_connection()

        print("\nMySQL connection established.")

        with pd.ExcelWriter(
            OUTPUT_FILE,
            engine="openpyxl"
        ) as writer:

            for sheet_name, view_name in VIEWS.items():

                df = extract_view(
                    connection,
                    view_name
                )

                if df.empty:

                    raise ValueError(
                        f"Empty SQL view: {view_name}"
                    )

                if "month_start" in df.columns:

                    df["month_start"] = pd.to_datetime(
                        df["month_start"],
                        errors="raise"
                    )

                df.to_excel(
                    writer,
                    sheet_name=sheet_name,
                    index=False
                )

                worksheet = writer.sheets[
                    sheet_name
                ]

                format_worksheet(
                    worksheet,
                    df,
                    sheet_name
                )

                total_records += len(df)

                export_summary.append([
                    sheet_name,
                    view_name,
                    len(df),
                    "PASS"
                ])

                print(
                    f"Exported: {sheet_name:<25}"
                    f"{len(df):>10,} records"
                )

            create_dashboard(writer.book)

            create_documentation(
                writer.book,
                export_summary
            )

        print("\n" + "=" * 70)
        print("EXCEL EXPORT COMPLETED SUCCESSFULLY")
        print("=" * 70)

        print("Analytical datasets:", len(VIEWS))

        print("Total worksheets:", len(VIEWS) + 2)

        print(
            "Total exported records:",
            f"{total_records:,}"
        )

        print("Workbook saved to:")

        print(OUTPUT_FILE)

        print("=" * 70)

    except Exception as error:

        print("\nEXCEL EXPORT FAILED")

        print("Error:", error)

        raise

    finally:

        if connection is not None:

            if connection.is_connected():

                connection.close()

        print("\nDatabase connection closed.")


if __name__ == "__main__":
    export_to_excel()
