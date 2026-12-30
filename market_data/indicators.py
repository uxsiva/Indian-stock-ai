
import pandas as pd


def calculate_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate technical indicators using historical OHLCV data.
    """

    if data.empty:
        raise ValueError("Market data is empty.")

    df = data.copy()

    # Simple Moving Averages
    df["SMA_20"] = df["Close"].rolling(window=20).mean()
    df["SMA_50"] = df["Close"].rolling(window=50).mean()
    df["SMA_200"] = df["Close"].rolling(window=200).mean()

    # Exponential Moving Averages
    df["EMA_9"] = df["Close"].ewm(span=9, adjust=False).mean()
    df["EMA_21"] = df["Close"].ewm(span=21, adjust=False).mean()

    # Relative Strength Index (RSI 14)
    delta = df["Close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1 / 14,
        min_periods=14,
        adjust=False
    ).mean()

    avg_loss = loss.ewm(
        alpha=1 / 14,
        min_periods=14,
        adjust=False
    ).mean()

    rs = avg_gain / avg_loss

    df["RSI_14"] = 100 - (100 / (1 + rs))

    # MACD
    ema_12 = df["Close"].ewm(span=12, adjust=False).mean()
    ema_26 = df["Close"].ewm(span=26, adjust=False).mean()

    df["MACD"] = ema_12 - ema_26

    df["MACD_Signal"] = df["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    df["MACD_Histogram"] = df["MACD"] - df["MACD_Signal"]

    # Bollinger Bands (20, 2)
    df["BB_Middle"] = df["Close"].rolling(20).mean()

    rolling_std = df["Close"].rolling(20).std()

    df["BB_Upper"] = df["BB_Middle"] + (2 * rolling_std)
    df["BB_Lower"] = df["BB_Middle"] - (2 * rolling_std)

    # Average True Range (ATR 14)
    previous_close = df["Close"].shift(1)

    true_range = pd.concat(
        [
            df["High"] - df["Low"],
            (df["High"] - previous_close).abs(),
            (df["Low"] - previous_close).abs()
        ],
        axis=1
    ).max(axis=1)

    df["ATR_14"] = true_range.ewm(
        alpha=1 / 14,
        min_periods=14,
        adjust=False
    ).mean()

    return df


if __name__ == "__main__":
    from market_data.data_fetcher import get_historical_data

    stock_data = get_historical_data("RELIANCE", period="1y")

    result = calculate_indicators(stock_data)

    columns = [
        "Close",
        "SMA_20",
        "SMA_50",
        "EMA_9",
        "EMA_21",
        "RSI_14",
        "MACD",
        "MACD_Signal",
        "ATR_14"
    ]

    print("\nRELIANCE - TECHNICAL INDICATORS")
    print(result[columns].tail(5).round(2))
