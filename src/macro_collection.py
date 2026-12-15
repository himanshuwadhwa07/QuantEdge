
import pandas as pd
import requests
from pathlib import Path
from datetime import date
from io import StringIO

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# Macroeconomic indicators
INDICATORS = {
    "FEDFUNDS": ("Federal Funds Rate", "Monthly", "Percent"),
    "CPIAUCSL": ("Consumer Price Index", "Monthly", "Index"),
    "DGS10": ("10-Year Treasury Yield", "Daily", "Percent"),
    "UNRATE": ("Unemployment Rate", "Monthly", "Percent"),
    "VIXCLS": ("Volatility Index", "Daily", "Index"),
    "GDP": ("Gross Domestic Product", "Quarterly", "Billions USD")
}

START_DATE = "2020-01-01"
END_DATE = date.today().isoformat()

URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"


def collect_macro_data():

    all_data = []
    failed_indicators = []

    print("\n" + "=" * 50)
    print("QUANTEDGE - MACROECONOMIC DATA COLLECTION")
    print("=" * 50)

    for series_id, details in INDICATORS.items():

        name, frequency, unit = details

        print(f"\nDownloading {name}...")

        try:
            response = requests.get(
                URL,
                params={
                    "id": series_id,
                    "cosd": START_DATE,
                    "coed": END_DATE
                },
                timeout=60
            )

            response.raise_for_status()

            df = pd.read_csv(StringIO(response.text))

            if df.empty or series_id not in df.columns:
                raise ValueError("Invalid or empty dataset")

            df = df.rename(
                columns={
                    df.columns[0]: "Date",
                    series_id: "Value"
                }
            )

            df["Date"] = pd.to_datetime(df["Date"])

            df["Value"] = pd.to_numeric(
                df["Value"],
                errors="coerce"
            )

            df["Series_ID"] = series_id
            df["Indicator"] = name
            df["Frequency"] = frequency
            df["Unit"] = unit
            df["Source"] = "FRED"

            all_data.append(df)

            print(f"Success: {len(df)} records")
            print(f"Missing values: {df['Value'].isna().sum()}")

        except Exception as error:

            failed_indicators.append(series_id)
            print(f"Failed: {error}")

    if not all_data:
        print("No macroeconomic data was downloaded.")
        return

    macro_data = pd.concat(
        all_data,
        ignore_index=True
    )

    macro_data = macro_data[
        [
            "Date",
            "Series_ID",
            "Indicator",
            "Value",
            "Frequency",
            "Unit",
            "Source"
        ]
    ]

    macro_data = macro_data.sort_values(
        ["Series_ID", "Date"]
    )

    output_path = RAW_DIR / "macro_data.csv"

    macro_data.to_csv(output_path, index=False)

    print("\n" + "=" * 50)
    print("MACROECONOMIC DATA SUMMARY")
    print("=" * 50)

    print(f"Total records: {len(macro_data):,}")
    print(f"Indicators collected: {macro_data['Series_ID'].nunique()}")
    print(f"Missing values: {macro_data['Value'].isna().sum()}")
    print(f"Start date: {macro_data['Date'].min()}")
    print(f"End date: {macro_data['Date'].max()}")
    print(f"Failed indicators: {failed_indicators}")
    print(f"File saved to: {output_path}")


if __name__ == "__main__":
    collect_macro_data()
