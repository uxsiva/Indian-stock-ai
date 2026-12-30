
import yfinance as yf
import pandas as pd


def get_historical_data(
    symbol: str,
    period: str = "6mo",
    interval: str = "1d"
) -> pd.DataFrame:
    """
    Retrieve historical NSE stock market data.

    Example:
        RELIANCE
        TCS
        INFY
        HDFCBANK
    """

    # Convert NSE symbol into Yahoo Finance format
    ticker_symbol = f"{symbol.upper()}.NS"

    print(f"Fetching market data for {ticker_symbol}...")

    # Download historical market data
    stock = yf.Ticker(ticker_symbol)

    data = stock.history(
        period=period,
        interval=interval,
        auto_adjust=False
    )

    # Check whether data is available
    if data.empty:
        raise ValueError(
            f"No historical data available for {ticker_symbol}"
        )

    # Remove incomplete candles
    required_columns = ["Open", "High", "Low", "Close", "Volume"]

    data = data.dropna(subset=required_columns)

    if data.empty:
        raise ValueError(
            f"No valid candles available for {ticker_symbol}"
        )

    return data


if __name__ == "__main__":
    # Test with Reliance Industries
    df = get_historical_data("RELIANCE")

    print("\nHistorical Market Data")
    print(df[["Open", "High", "Low", "Close", "Volume"]].tail())

    print("\nTotal valid candles:", len(df))
