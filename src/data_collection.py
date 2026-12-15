
import yfinance as yf
import pandas as pd
from pathlib import Path
from datetime import date, timedelta

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# Financial assets and their sectors
ASSETS = {
    "AAPL": "Technology",
    "MSFT": "Technology",
    "NVDA": "Technology",
    "GOOGL": "Technology",
    "AMZN": "Technology",
    "JPM": "Banking",
    "BAC": "Banking",
    "GS": "Banking",
    "AIG": "Insurance",
    "ALL": "Insurance",
    "PGR": "Insurance",
    "JNJ": "Healthcare",
    "UNH": "Healthcare",
    "XOM": "Energy",
    "CVX": "Energy",
    "SPY": "ETF",
    "QQQ": "ETF",
    "GLD": "ETF",
    "TLT": "ETF",
    "VTI": "ETF"
}

START_DATE = "2020-01-01"
END_DATE = (date.today() + timedelta(days=1)).isoformat()


def collect_market_data():

    all_data = []
    failed_assets = []

    print("\n" + "=" * 50)
    print("QUANTEDGE - MARKET DATA COLLECTION")
    print("=" * 50)

    for ticker, sector in ASSETS.items():

        print(f"\nDownloading {ticker}...")

        try:
            df = yf.download(
                ticker,
                start=START_DATE,
                end=END_DATE,
                auto_adjust=False,
                progress=False
            )

            if df.empty:
                failed_assets.append(ticker)
                print(f"No data available for {ticker}")
                continue

            # Handle multi-level column names
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df = df.reset_index()

            df["Ticker"] = ticker
            df["Sector"] = sector

            all_data.append(df)

            print(f"Success: {len(df)} records")

        except Exception as error:
            failed_assets.append(ticker)
            print(f"Failed: {error}")

    if not all_data:
        print("No market data was downloaded.")
        return

    market_data = pd.concat(
        all_data,
        ignore_index=True
    )

    market_data = market_data[
        [
            "Date",
            "Ticker",
            "Sector",
            "Open",
            "High",
            "Low",
            "Close",
            "Adj Close",
            "Volume"
        ]
    ]

    output_path = RAW_DIR / "market_data.csv"

    market_data.to_csv(output_path, index=False)

    print("\n" + "=" * 50)
    print("DATA COLLECTION SUMMARY")
    print("=" * 50)

    print(f"Total records: {len(market_data):,}")
    print(f"Assets collected: {market_data['Ticker'].nunique()}")
    print(f"Start date: {market_data['Date'].min()}")
    print(f"End date: {market_data['Date'].max()}")
    print(f"Failed assets: {failed_assets}")
    print(f"File saved to: {output_path}")


if __name__ == "__main__":
    collect_market_data()
