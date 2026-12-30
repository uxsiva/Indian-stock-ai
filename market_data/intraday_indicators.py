
import pandas as pd


def calculate_intraday_indicators(data: pd.DataFrame) -> pd.DataFrame:

    if data.empty:
        raise ValueError("Market data is empty")

    df = data.copy()

    required = ["High", "Low", "Close", "Volume"]

    if not all(col in df.columns for col in required):
        raise ValueError("Missing required OHLCV columns")

    if (df["Volume"] < 0).any():
        raise ValueError("Volume cannot be negative")

    # Typical Price
    typical_price = (
        df["High"] + df["Low"] + df["Close"]
    ) / 3

    # Session VWAP (resets each trading day)
    session = pd.Series(
        df.index.date,
        index=df.index
    )

    cumulative_pv = (
        typical_price * df["Volume"]
    ).groupby(session).cumsum()

    cumulative_volume = (
        df["Volume"]
    ).groupby(session).cumsum()

    df["VWAP"] = (
        cumulative_pv /
        cumulative_volume.replace(0, float("nan"))
    )

    # Volume moving average
    df["Volume_SMA_20"] = (
        df["Volume"].rolling(20).mean()
    )

    # Relative volume
    df["Relative_Volume"] = (
        df["Volume"] / df["Volume_SMA_20"]
    )

    return df
