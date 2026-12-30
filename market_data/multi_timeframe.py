
import pandas as pd


def analyze_timeframe(df: pd.DataFrame) -> dict:
    """Determine directional bias from the latest candle."""

    if df.empty:
        raise ValueError("No market data available")

    required = [
        "Close",
        "EMA_9",
        "EMA_21",
        "RSI_14",
        "MACD_Histogram",
    ]

    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Missing indicators: {missing}")

    row = df.iloc[-1]

    if row[required].isna().any():
        return {
            "bias": "NEUTRAL",
            "reason": "Insufficient indicator data",
        }

    bullish = (
        row["Close"] > row["EMA_9"]
        and row["EMA_9"] > row["EMA_21"]
        and row["RSI_14"] > 50
        and row["MACD_Histogram"] > 0
    )

    bearish = (
        row["Close"] < row["EMA_9"]
        and row["EMA_9"] < row["EMA_21"]
        and row["RSI_14"] < 50
        and row["MACD_Histogram"] < 0
    )

    if bullish:
        return {
            "bias": "BULLISH",
            "reason": "All trend conditions positive",
        }

    if bearish:
        return {
            "bias": "BEARISH",
            "reason": "All trend conditions negative",
        }

    return {
        "bias": "NEUTRAL",
        "reason": "Mixed indicator conditions",
    }


def generate_multi_timeframe_analysis(
    daily: pd.DataFrame,
    fifteen_min: pd.DataFrame,
    five_min: pd.DataFrame,
) -> dict:

    daily_result = analyze_timeframe(daily)
    fifteen_result = analyze_timeframe(fifteen_min)
    five_result = analyze_timeframe(five_min)

    if (
        daily_result["bias"] == "BULLISH"
        and fifteen_result["bias"] == "BULLISH"
    ):
        direction = "BULLISH"

    elif (
        daily_result["bias"] == "BEARISH"
        and fifteen_result["bias"] == "BEARISH"
    ):
        direction = "BEARISH"

    else:
        direction = "NEUTRAL"

    if direction == "BULLISH" and five_result["bias"] == "BULLISH":
        signal = "BUY"

    elif direction == "BEARISH" and five_result["bias"] == "BEARISH":
        signal = "SELL"

    else:
        signal = "WAIT"

    return {
        "daily": daily_result,
        "15m": fifteen_result,
        "5m": five_result,
        "overall_direction": direction,
        "signal": signal,
    }
