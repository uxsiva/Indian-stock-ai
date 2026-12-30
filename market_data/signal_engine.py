
import pandas as pd


def generate_signals(data: pd.DataFrame) -> pd.DataFrame:
    """
    Generate preliminary intraday BUY / SELL / WAIT signals.

    Requires:
    Close, EMA_9, EMA_21, RSI_14,
    MACD_Histogram, VWAP, Relative_Volume
    """

    df = data.copy()

    required = [
        "Close",
        "EMA_9",
        "EMA_21",
        "RSI_14",
        "MACD_Histogram",
        "VWAP",
        "Relative_Volume"
    ]

    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Missing indicators: {missing}")

    df["Signal"] = "WAIT"
    df["Signal_Reason"] = "Conditions not satisfied"

    valid = df[required].notna().all(axis=1)

    buy = (
        (df["Close"] > df["VWAP"]) &
        (df["EMA_9"] > df["EMA_21"]) &
        (df["RSI_14"] > 50) &
        (df["RSI_14"] < 70) &
        (df["MACD_Histogram"] > 0) &
        (df["Relative_Volume"] >= 1.2)
    )

    sell = (
        (df["Close"] < df["VWAP"]) &
        (df["EMA_9"] < df["EMA_21"]) &
        (df["RSI_14"] < 50) &
        (df["RSI_14"] > 30) &
        (df["MACD_Histogram"] < 0) &
        (df["Relative_Volume"] >= 1.2)
    )

    df.loc[valid & buy, "Signal"] = "BUY"
    df.loc[valid & sell, "Signal"] = "SELL"

    df.loc[valid & buy, "Signal_Reason"] = (
        "Bullish EMA, VWAP, RSI, MACD and volume confirmation"
    )

    df.loc[valid & sell, "Signal_Reason"] = (
        "Bearish EMA, VWAP, RSI, MACD and volume confirmation"
    )

    return df
