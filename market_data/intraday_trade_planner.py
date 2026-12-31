
"""
Intraday Trade Planner
----------------------
Analysis-only planner for Indian stocks.

Uses:
- Daily timeframe
- 15-minute timeframe
- 5-minute timeframe

Important:
Opportunity scores are heuristic, not validated trading probabilities.
A setup is not an instruction to place a trade.
"""

from __future__ import annotations

import sys
from typing import Any

import pandas as pd

from market_data.stock_scanner import (
    prepare_daily_data,
    prepare_intraday_data,
)


# Initial heuristic weights. These need backtesting and calibration.
WEIGHTS = {
    "market_structure": 15,
    "stock_trend": 20,
    "timeframe_confirmation": 20,
    "price_action": 15,
    "volume_participation": 15,
    "momentum": 10,
    "support_resistance": 5,
}

SCORE_LEVELS = [
    (80, "STRONG"),
    (65, "GOOD"),
    (50, "DEVELOPING"),
    (35, "WEAK"),
    (0, "VERY_WEAK"),
]


def _number(value: Any, default: float = 0.0) -> float:
    """Safely convert a value to float."""
    try:
        result = float(value)
        if pd.isna(result):
            return default
        return result
    except (TypeError, ValueError):
        return default


def _last_value(df: pd.DataFrame, column: str, default=0.0) -> float:
    if df is None or df.empty or column not in df.columns:
        return default
    return _number(df[column].iloc[-1], default)


def _score_label(score: float) -> str:
    for threshold, label in SCORE_LEVELS:
        if score >= threshold:
            return label
    return "VERY_WEAK"


def _trend_bias(df: pd.DataFrame) -> str:
    """Determine trend from EMA structure and price."""
    close = _last_value(df, "Close")
    ema9 = _last_value(df, "EMA_9")
    ema21 = _last_value(df, "EMA_21")
    sma20 = _last_value(df, "SMA_20")

    if close <= 0 or ema9 <= 0 or ema21 <= 0:
        return "UNKNOWN"

    if close > ema9 > ema21:
        return "BULLISH"

    if close < ema9 < ema21:
        return "BEARISH"

    if sma20 > 0:
        if close > sma20:
            return "MILD_BULLISH"
        if close < sma20:
            return "MILD_BEARISH"

    return "NEUTRAL"


def _momentum_bias(df: pd.DataFrame) -> str:
    rsi = _last_value(df, "RSI_14")
    histogram = _last_value(df, "MACD_Histogram")

    if rsi >= 55 and histogram > 0:
        return "BULLISH"

    if rsi <= 45 and histogram < 0:
        return "BEARISH"

    return "NEUTRAL"


def _volume_score(df: pd.DataFrame, direction: str) -> int:
    relative_volume = _last_value(df, "Relative_Volume")

    # Participation is useful, but does not establish direction alone.
    if relative_volume < 0.8:
        return 0

    if relative_volume >= 1.5:
        return 15

    if relative_volume >= 1.0:
        return 10

    return 5


def _market_direction_score(
    daily_bias: str,
    direction: str,
) -> int:
    if direction == "LONG":
        if daily_bias == "BULLISH":
            return 15
        if daily_bias == "MILD_BULLISH":
            return 10
        if daily_bias == "NEUTRAL":
            return 7
        if daily_bias == "MILD_BEARISH":
            return 4
        return 0

    if daily_bias == "BEARISH":
        return 15
    if daily_bias == "MILD_BEARISH":
        return 10
    if daily_bias == "NEUTRAL":
        return 7
    if daily_bias == "MILD_BULLISH":
        return 4

    return 0


def _trend_score(
    daily_bias: str,
    fifteen_bias: str,
    five_bias: str,
    direction: str,
) -> int:
    bullish = {"BULLISH", "MILD_BULLISH"}
    bearish = {"BEARISH", "MILD_BEARISH"}

    wanted = bullish if direction == "LONG" else bearish

    score = 0

    if daily_bias in wanted:
        score += 8
    if fifteen_bias in wanted:
        score += 7
    if five_bias in wanted:
        score += 5

    return score


def _timeframe_score(
    daily_bias: str,
    fifteen_bias: str,
    five_bias: str,
    direction: str,
) -> int:
    biases = [daily_bias, fifteen_bias, five_bias]

    wanted = (
        {"BULLISH", "MILD_BULLISH"}
        if direction == "LONG"
        else {"BEARISH", "MILD_BEARISH"}
    )

    matching = sum(1 for bias in biases if bias in wanted)

    return {
        3: 20,
        2: 13,
        1: 7,
        0: 0,
    }[matching]


def _momentum_score(df: pd.DataFrame, direction: str) -> int:
    rsi = _last_value(df, "RSI_14")
    histogram = _last_value(df, "MACD_Histogram")

    if direction == "LONG":
        if rsi >= 55 and histogram > 0:
            return 10
        if rsi >= 50 and histogram > 0:
            return 7
        if rsi >= 45:
            return 4
        return 0

    if rsi <= 45 and histogram < 0:
        return 10
    if rsi <= 50 and histogram < 0:
        return 7
    if rsi <= 55:
        return 4

    return 0


def _price_action_score(
    df: pd.DataFrame,
    direction: str,
) -> int:
    if len(df) < 3:
        return 0

    recent = df.tail(3)

    close = _number(recent["Close"].iloc[-1])
    previous_close = _number(recent["Close"].iloc[-2])

    if direction == "LONG":
        return 15 if close > previous_close else 6

    return 15 if close < previous_close else 6


def _support_resistance_score(
    df: pd.DataFrame,
    direction: str,
) -> int:
    if len(df) < 10:
        return 0

    recent = df.tail(20)
    close = _number(recent["Close"].iloc[-1])
    high = _number(recent["High"].iloc[:-1].max())
    low = _number(recent["Low"].iloc[:-1].min())

    if close <= 0:
        return 0

    if direction == "LONG":
        distance = abs(high - close) / close
    else:
        distance = abs(close - low) / close

    if distance <= 0.005:
        return 5

    if distance <= 0.015:
        return 3

    return 1


def _calculate_opportunity(
    daily: pd.DataFrame,
    fifteen: pd.DataFrame,
    five: pd.DataFrame,
    direction: str,
) -> dict:
    daily_bias = _trend_bias(daily)
    fifteen_bias = _trend_bias(fifteen)
    five_bias = _trend_bias(five)

    factors = {
        "market_structure": _market_direction_score(
            daily_bias, direction
        ),
        "stock_trend": _trend_score(
            daily_bias, fifteen_bias, five_bias, direction
        ),
        "timeframe_confirmation": _timeframe_score(
            daily_bias, fifteen_bias, five_bias, direction
        ),
        "price_action": _price_action_score(five, direction),
        "volume_participation": _volume_score(five, direction),
        "momentum": _momentum_score(five, direction),
        "support_resistance": _support_resistance_score(
            five, direction
        ),
    }

    score = sum(factors.values())

    return {
        "direction": direction,
        "score": score,
        "classification": _score_label(score),
        "factors": factors,
        "timeframe_bias": {
            "daily": daily_bias,
            "15m": fifteen_bias,
            "5m": five_bias,
        },
    }


def _build_conditional_setup(
    df: pd.DataFrame,
    direction: str,
) -> dict:
    """
    Create conditional levels from completed candles.

    These are estimates for further review, not live order prices.
    """
    if len(df) < 20:
        return {
            "status": "WAIT",
            "reason": "Insufficient completed candles for setup levels.",
        }

    recent = df.tail(20)
    latest = df.iloc[-1]

    close = _number(latest["Close"])
    atr = _number(latest.get("ATR_14", 0))

    if close <= 0 or atr <= 0:
        return {
            "status": "WAIT",
            "reason": "Valid close price or ATR is unavailable.",
        }

    # Exclude the latest candle from the breakout reference range.
    reference = recent.iloc[:-1]
    reference_high = _number(reference["High"].max())
    reference_low = _number(reference["Low"].min())

    if direction == "LONG":
        entry = reference_high
        stop = min(
            _number(reference["Low"].tail(5).min()),
            entry - (1.5 * atr),
        )

        risk = entry - stop
        target1 = entry + (2 * risk)
        target2 = entry + (3 * risk)

        triggered = close > entry

    else:
        entry = reference_low
        stop = max(
            _number(reference["High"].tail(5).max()),
            entry + (1.5 * atr),
        )

        risk = stop - entry
        target1 = entry - (2 * risk)
        target2 = entry - (3 * risk)

        triggered = close < entry

    if risk <= 0:
        return {
            "status": "WAIT",
            "reason": "Invalid risk distance. Setup levels unavailable.",
        }

    return {
        "status": "TRIGGERED_CONDITIONALLY" if triggered else "WAIT",
        "entry_trigger": round(entry, 2),
        "stop_loss": round(stop, 2),
        "target_1": round(target1, 2),
        "target_2": round(target2, 2),
        "risk_per_share": round(risk, 2),
        "reward_risk_ratio": {
            "target_1": 2.0,
            "target_2": 3.0,
        },
        "latest_close": round(close, 2),
        "atr": round(atr, 2),
        "trigger_condition": (
            "Latest completed candle close above reference high"
            if direction == "LONG"
            else "Latest completed candle close below reference low"
        ),
        "note": (
            "Conditional technical levels only. Confirm market status, "
            "data freshness, liquidity and price action before any decision."
        ),
    }


def analyze_intraday_stock(symbol: str) -> dict:
    """
    Analyse one stock for intraday long and short opportunities.
    """

    symbol = symbol.strip().upper()

    if not symbol:
        raise ValueError("Please provide a valid stock symbol.")

    print(f"\nFetching analysis data for {symbol}...")

    daily = prepare_daily_data(symbol)

    fifteen = prepare_intraday_data(
        symbol=symbol,
        period="5d",
        fetch_interval="15m",
        validation_interval="15m",
    )

    five = prepare_intraday_data(
        symbol=symbol,
        period="5d",
        fetch_interval="5m",
        validation_interval="5m",
    )

    if daily.empty or fifteen.empty or five.empty:
        raise ValueError("One or more timeframes returned no data.")

    long_result = _calculate_opportunity(
        daily, fifteen, five, "LONG"
    )

    short_result = _calculate_opportunity(
        daily, fifteen, five, "SHORT"
    )

    long_result["conditional_setup"] = _build_conditional_setup(
        five, "LONG"
    )

    short_result["conditional_setup"] = _build_conditional_setup(
        five, "SHORT"
    )

    timestamp = five.index[-1]

    result = {
        "symbol": symbol,
        "data_source": "Yahoo Finance via yfinance",
        "live_data_verified": False,
        "latest_candle_timestamp": str(timestamp),
        "data_warning": (
            "Market data is not independently verified as live. "
            "Do not use these levels as live execution instructions."
        ),
        "daily_close": round(
            _number(daily["Close"].iloc[-1]), 2
        ),
        "latest_intraday_close": round(
            _number(five["Close"].iloc[-1]), 2
        ),
        "long_opportunity": long_result,
        "short_opportunity": short_result,
        "methodology": {
            "type": "Heuristic weighted scoring",
            "maximum_score": 100,
            "weights": WEIGHTS,
            "validated": False,
        },
    }

    return result


def print_analysis(result: dict) -> None:
    print("\n" + "=" * 60)
    print(f"INTRADAY TRADE ANALYSIS: {result['symbol']}")
    print("=" * 60)

    print(f"Daily close: {result['daily_close']}")
    print(f"Latest intraday close: {result['latest_intraday_close']}")
    print(f"Latest candle: {result['latest_candle_timestamp']}")

    for key in ("long_opportunity", "short_opportunity"):
        opportunity = result[key]

        print("\n" + "-" * 45)
        print(opportunity["direction"])
        print("-" * 45)

        print(
            f"Opportunity score: {opportunity['score']}/100"
        )
        print(f"Classification: {opportunity['classification']}")

        print("\nTimeframe bias:")
        for timeframe, bias in opportunity["timeframe_bias"].items():
            print(f"  {timeframe}: {bias}")

        print("\nScore breakdown:")
        for factor, score in opportunity["factors"].items():
            print(f"  {factor}: {score}")

        print("\nConditional setup:")
        for field, value in opportunity["conditional_setup"].items():
            print(f"  {field}: {value}")

    print("\n" + "=" * 60)
    print("WARNING: Yahoo Finance data is not verified live.")
    print("Scores and setup rules are not yet backtested.")
    print("This is analysis only, not a trade instruction.")
    print("=" * 60)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(
            "Usage: uv run python -m "
            "market_data.intraday_trade_planner SYMBOL"
        )
        sys.exit(1)

    stock_symbol = sys.argv[1]

    try:
        analysis = analyze_intraday_stock(stock_symbol)
        print_analysis(analysis)

    except Exception as exc:
        print(f"\nAnalysis failed: {exc}")
        sys.exit(1)
