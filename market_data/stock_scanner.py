
import pandas as pd

from market_data.candle_validation import get_completed_candles
from market_data.data_fetcher import get_historical_data
from market_data.indicators import calculate_indicators
from market_data.intraday_indicators import calculate_intraday_indicators
from market_data.signal_engine import generate_signals
from market_data.multi_timeframe import generate_multi_timeframe_analysis
from market_data.market_filter import get_market_trend


def prepare_daily_data(symbol: str) -> pd.DataFrame:
    df = get_historical_data(
        symbol,
        period="6mo",
        interval="1d",
    )

    if df is None or df.empty:
        raise ValueError(f"No daily data available for {symbol}")

    df = calculate_indicators(df)
    return df


def prepare_intraday_data(
    symbol: str,
    period: str,
    fetch_interval: str,
    validation_interval: str,
) -> pd.DataFrame:

    df = get_historical_data(
        symbol,
        period=period,
        interval=fetch_interval,
    )

    if df is None or df.empty:
        raise ValueError(
            f"No intraday data available for {symbol} ({fetch_interval})"
        )

    df = get_completed_candles(
        df,
        interval=validation_interval,
    )

    df = calculate_indicators(df)
    df = calculate_intraday_indicators(df)

    return df


def scan_stocks(
    symbols: list[str],
    period: str = "5d",
    interval: str = "5m",
) -> dict:

    results = []
    errors = []

    # Analyse the broader market once per scan
    try:
        market = get_market_trend()
        market_status = market["Market_Trend"]
        market_error = None

    except Exception as e:
        market = None
        market_status = "UNKNOWN"
        market_error = str(e)

    for symbol in symbols:
        try:
            print(f"Scanning {symbol}...")

            # 1. Daily trend
            daily = prepare_daily_data(symbol)

            # 2. Fifteen-minute trend
            fifteen_min = prepare_intraday_data(
                symbol,
                period,
                "15m",
                "15min",
            )

            # 3. Five-minute trend
            five_min = prepare_intraday_data(
                symbol,
                period,
                interval,
                "5min",
            )

            # 4. Multi-timeframe confirmation
            mtf = generate_multi_timeframe_analysis(
                daily,
                fifteen_min,
                five_min,
            )

            # 5. Existing VWAP and volume signal
            five_min = generate_signals(five_min)
            latest = five_min.iloc[-1]

            preliminary_signal = latest["Signal"]
            final_signal = "WAIT"

            if (
                mtf["signal"] == "BUY"
                and preliminary_signal == "BUY"
            ):
                final_signal = "BUY"

            elif (
                mtf["signal"] == "SELL"
                and preliminary_signal == "SELL"
            ):
                final_signal = "SELL"

            # Market context is displayed separately.
            # It does not automatically override stock signals yet.

            market_alignment = "NOT_CONFIRMED"

            if market_status == "BULLISH" and final_signal == "BUY":
                market_alignment = "ALIGNED"

            elif market_status == "BEARISH" and final_signal == "SELL":
                market_alignment = "ALIGNED"

            elif market_status == "NEUTRAL":
                market_alignment = "NEUTRAL"

            results.append({
                "Symbol": symbol,
                "Signal": final_signal,
                "Market_Trend": market_status,
                "Market_Alignment": market_alignment,
                "5m_Signal": preliminary_signal,
                "Daily_Bias": mtf["daily"]["bias"],
                "15m_Bias": mtf["15m"]["bias"],
                "5m_Bias": mtf["5m"]["bias"],
                "MTF_Signal": mtf["signal"],
                "Close": round(float(latest["Close"]), 2),
                "RSI_14": round(float(latest["RSI_14"]), 2),
                "Relative_Volume": (
                    round(float(latest["Relative_Volume"]), 2)
                    if pd.notna(latest["Relative_Volume"])
                    else None
                ),
                "Signal_Reason": latest["Signal_Reason"],
                "Timestamp": str(five_min.index[-1]),
            })

        except Exception as e:
            errors.append({
                "Symbol": symbol,
                "Error": str(e),
            })

    priority = {
        "BUY": 0,
        "SELL": 1,
        "WAIT": 2,
    }

    results.sort(
        key=lambda x: (
            priority.get(x["Signal"], 3),
            -(x["Relative_Volume"] or 0),
        )
    )

    return {
        "Scanned": len(symbols),
        "Successful": len(results),
        "Failed": len(errors),
        "Market_Trend": market_status,
        "Market_Analysis": market,
        "Market_Error": market_error,
        "Results": results,
        "Errors": errors,
        "Data_Source": "Yahoo Finance via yfinance",
        "Live_Data_Verified": False,
    }

import pandas as pd

from market_data.candle_validation import get_completed_candles
from market_data.data_fetcher import get_historical_data
from market_data.indicators import calculate_indicators
from market_data.intraday_indicators import calculate_intraday_indicators
from market_data.signal_engine import generate_signals
from market_data.multi_timeframe import generate_multi_timeframe_analysis
from market_data.market_filter import get_market_trend


def prepare_daily_data(symbol: str) -> pd.DataFrame:
    df = get_historical_data(
        symbol,
        period="6mo",
        interval="1d",
    )

    if df is None or df.empty:
        raise ValueError(f"No daily data available for {symbol}")

    df = calculate_indicators(df)
    return df


def prepare_intraday_data(
    symbol: str,
    period: str,
    fetch_interval: str,
    validation_interval: str,
) -> pd.DataFrame:

    df = get_historical_data(
        symbol,
        period=period,
        interval=fetch_interval,
    )

    if df is None or df.empty:
        raise ValueError(
            f"No intraday data available for {symbol} ({fetch_interval})"
        )

    df = get_completed_candles(
        df,
        interval=validation_interval,
    )

    df = calculate_indicators(df)
    df = calculate_intraday_indicators(df)

    return df


def scan_stocks(
    symbols: list[str],
    period: str = "5d",
    interval: str = "5m",
) -> dict:

    results = []
    errors = []

    # Analyse the broader market once per scan
    try:
        market = get_market_trend()
        market_status = market["Market_Trend"]
        market_error = None

    except Exception as e:
        market = None
        market_status = "UNKNOWN"
        market_error = str(e)

    for symbol in symbols:
        try:
            print(f"Scanning {symbol}...")

            # 1. Daily trend
            daily = prepare_daily_data(symbol)

            # 2. Fifteen-minute trend
            fifteen_min = prepare_intraday_data(
                symbol,
                period,
                "15m",
                "15min",
            )

            # 3. Five-minute trend
            five_min = prepare_intraday_data(
                symbol,
                period,
                interval,
                "5min",
            )

            # 4. Multi-timeframe confirmation
            mtf = generate_multi_timeframe_analysis(
                daily,
                fifteen_min,
                five_min,
            )

            # 5. Existing VWAP and volume signal
            five_min = generate_signals(five_min)
            latest = five_min.iloc[-1]

            preliminary_signal = latest["Signal"]
            final_signal = "WAIT"

            if (
                mtf["signal"] == "BUY"
                and preliminary_signal == "BUY"
            ):
                final_signal = "BUY"

            elif (
                mtf["signal"] == "SELL"
                and preliminary_signal == "SELL"
            ):
                final_signal = "SELL"

            # Market context is displayed separately.
            # It does not automatically override stock signals yet.

            market_alignment = "NOT_CONFIRMED"

            if market_status == "BULLISH" and final_signal == "BUY":
                market_alignment = "ALIGNED"

            elif market_status == "BEARISH" and final_signal == "SELL":
                market_alignment = "ALIGNED"

            elif market_status == "NEUTRAL":
                market_alignment = "NEUTRAL"

            results.append({
                "Symbol": symbol,
                "Signal": final_signal,
                "Market_Trend": market_status,
                "Market_Alignment": market_alignment,
                "5m_Signal": preliminary_signal,
                "Daily_Bias": mtf["daily"]["bias"],
                "15m_Bias": mtf["15m"]["bias"],
                "5m_Bias": mtf["5m"]["bias"],
                "MTF_Signal": mtf["signal"],
                "Close": round(float(latest["Close"]), 2),
                "RSI_14": round(float(latest["RSI_14"]), 2),
                "Relative_Volume": (
                    round(float(latest["Relative_Volume"]), 2)
                    if pd.notna(latest["Relative_Volume"])
                    else None
                ),
                "Signal_Reason": latest["Signal_Reason"],
                "Timestamp": str(five_min.index[-1]),
            })

        except Exception as e:
            errors.append({
                "Symbol": symbol,
                "Error": str(e),
            })

    priority = {
        "BUY": 0,
        "SELL": 1,
        "WAIT": 2,
    }

    results.sort(
        key=lambda x: (
            priority.get(x["Signal"], 3),
            -(x["Relative_Volume"] or 0),
        )
    )

    return {
        "Scanned": len(symbols),
        "Successful": len(results),
        "Failed": len(errors),
        "Market_Trend": market_status,
        "Market_Analysis": market,
        "Market_Error": market_error,
        "Results": results,
        "Errors": errors,
        "Data_Source": "Yahoo Finance via yfinance",
        "Live_Data_Verified": False,
    }
