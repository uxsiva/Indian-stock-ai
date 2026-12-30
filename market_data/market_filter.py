
from market_data.data_fetcher import get_historical_data
from market_data.indicators import calculate_indicators
from market_data.multi_timeframe import analyze_timeframe


def analyse_index(symbol: str) -> dict:
    """Calculate the technical trend of an Indian market index."""

    df = get_historical_data(
        symbol,
        period="6mo",
        interval="1d",
    )

    if df is None or df.empty:
        raise ValueError(f"No data available for {symbol}")

    df = calculate_indicators(df)

    result = analyze_timeframe(df)

    latest = df.iloc[-1]

    return {
        "Symbol": symbol,
        "Bias": result["bias"],
        "Reason": result["reason"],
        "Close": round(float(latest["Close"]), 2),
        "RSI_14": round(float(latest["RSI_14"]), 2),
        "Timestamp": str(df.index[-1]),
    }


def get_market_trend() -> dict:
    """Determine the broader Indian market direction."""

    nifty = analyse_index("NIFTY50")
    banknifty = analyse_index("BANKNIFTY")

    if (
        nifty["Bias"] == "BULLISH"
        and banknifty["Bias"] == "BULLISH"
    ):
        overall = "BULLISH"

    elif (
        nifty["Bias"] == "BEARISH"
        and banknifty["Bias"] == "BEARISH"
    ):
        overall = "BEARISH"

    else:
        overall = "NEUTRAL"

    return {
        "Market_Trend": overall,
        "NIFTY50": nifty,
        "BANKNIFTY": banknifty,
        "Data_Source": "Yahoo Finance via yfinance",
        "Live_Data_Verified": False,
    }
