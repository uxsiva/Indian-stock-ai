
import pandas as pd

from market_data.multi_timeframe import (
    generate_multi_timeframe_analysis
)

from market_data.risk_management import (
    calculate_trade_plan
)

from market_data.candle_validation import (
    get_completed_candles
)


def create_trade_plan(
    daily: pd.DataFrame,
    fifteen_min: pd.DataFrame,
    five_min: pd.DataFrame,
    trading_style: str = "intraday",
    capital: float = 200000,
    daily_loss_used: float = 0.0,
) -> dict:
    """
    Generate a trade plan using completed candles.

    Intraday risk: 0.75%
    Swing risk: 1%
    Maximum daily loss: 2%

    Trading execution is not performed.
    """

    trading_style = trading_style.lower()

    if trading_style not in ("intraday", "swing"):
        return {
            "status": "REJECTED",
            "reason": "Trading style must be intraday or swing."
        }

    # Validate capital and daily loss inputs
    if capital <= 0 or daily_loss_used < 0:
        return {
            "status": "REJECTED",
            "reason": "Invalid capital or daily loss value."
        }

    try:
        daily = get_completed_candles(
            daily,
            interval="1d"
        )

        fifteen_min = get_completed_candles(
            fifteen_min,
            interval="15min"
        )

        five_min = get_completed_candles(
            five_min,
            interval="5min"
        )

    except ValueError as error:
        return {
            "status": "REJECTED",
            "reason": str(error)
        }

    # Generate multi-timeframe analysis
    analysis = generate_multi_timeframe_analysis(
        daily=daily,
        fifteen_min=fifteen_min,
        five_min=five_min
    )

    signal = analysis["signal"]

    if signal not in ("BUY", "SELL"):
        return {
            "status": "NO_TRADE",
            "reason": "Multi-timeframe signal is not confirmed.",
            "analysis": analysis,
            "trading_style": trading_style
        }

    # Get latest completed 5-minute candle
    latest = five_min.iloc[-1]

    required_columns = [
        "Close",
        "ATR_14"
    ]

    missing = [
        column
        for column in required_columns
        if column not in five_min.columns
    ]

    if missing:
        return {
            "status": "REJECTED",
            "reason": f"Missing required columns: {missing}",
            "analysis": analysis
        }

    if (
        pd.isna(latest["Close"])
        or pd.isna(latest["ATR_14"])
    ):
        return {
            "status": "REJECTED",
            "reason": "Incomplete entry price or ATR data.",
            "analysis": analysis
        }

    entry_price = float(latest["Close"])
    atr = float(latest["ATR_14"])

    if entry_price <= 0 or atr <= 0:
        return {
            "status": "REJECTED",
            "reason": "Entry price and ATR must be positive.",
            "analysis": analysis
        }

    # Calculate position size and risk
    risk_plan = calculate_trade_plan(
        entry_price=entry_price,
        atr=atr,
        direction=signal,
        trading_style=trading_style,
        capital=capital,
        daily_loss_used=daily_loss_used
    )

    return {
        "status": risk_plan["status"],
        "symbol_data": {
            "entry_price": entry_price,
            "atr": atr
        },
        "signal": signal,
        "trading_style": trading_style,
        "analysis": analysis,
        "trade_plan": risk_plan,
        "candle_timestamp": str(five_min.index[-1]),
        "trading_execution": "Disabled"
    }
