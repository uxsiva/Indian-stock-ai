
import yfinance as yf
import pandas as pd


# Yahoo Finance ticker mapping
INDEX_SYMBOLS = {
    "NIFTY50": "^NSEI",
    "NIFTY": "^NSEI",
    "BANKNIFTY": "^NSEBANK",
}


def get_historical_data(
    symbol: str,
    period: str = "6mo",
    interval: str = "1d"
) -> pd.DataFrame:
    """
    Retrieve historical NSE stock or index market data.

    Stocks:
        RELIANCE, TCS, INFY, HDFCBANK

    Indices:
        NIFTY50, NIFTY, BANKNIFTY
    """

    symbol = symbol.upper().strip()

    # Resolve index symbols or normal NSE stocks
    ticker_symbol = INDEX_SYMBOLS.get(
        symbol,
        f"{symbol}.NS"
    )

    print(f"Fetching market data for {ticker_symbol}...")

    stock = yf.Ticker(ticker_symbol)

    data = stock.history(
        period=period,
        interval=interval,
        auto_adjust=False
    )

    if data.empty:
        raise ValueError(
            f"No historical data available for {ticker_symbol}"
        )

    required_columns = ["Open", "High", "Low", "Close", "Volume"]

    data = data.dropna(subset=required_columns)

    if data.empty:
        raise ValueError(
            f"No valid candles available for {ticker_symbol}"
        )

    return data


if __name__ == "__main__":
    df = get_historical_data("RELIANCE")

    print("\nHistorical Market Data")
    print(df[["Open", "High", "Low", "Close", "Volume"]].tail())

    print("\nTotal valid candles:", len(df))
