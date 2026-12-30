
import math


DEFAULT_CAPITAL = 200000

RISK_PROFILES = {
    "intraday": 0.75,
    "swing": 1.0,
}

DEFAULT_MAX_DAILY_LOSS_PERCENT = 2.0
DEFAULT_ATR_MULTIPLIER = 1.5
DEFAULT_TARGET_R_MULTIPLES = (2.0, 3.0)
DEFAULT_MAX_CAPITAL_ALLOCATION = 100.0


def calculate_trade_plan(
    entry_price: float,
    atr: float,
    direction: str,
    trading_style: str = "intraday",
    capital: float = DEFAULT_CAPITAL,
    daily_loss_used: float = 0.0,
    risk_percent: float = None,
    atr_multiplier: float = DEFAULT_ATR_MULTIPLIER,
    target_r_multiples: tuple = DEFAULT_TARGET_R_MULTIPLES,
    max_capital_allocation_percent: float = DEFAULT_MAX_CAPITAL_ALLOCATION,
) -> dict:

    direction = direction.upper()
    trading_style = trading_style.lower()

    if direction not in ("BUY", "SELL"):
        raise ValueError("Direction must be BUY or SELL.")

    if trading_style not in RISK_PROFILES:
        raise ValueError("Trading style must be intraday or swing.")

    values = [
        entry_price, atr, capital, daily_loss_used,
        atr_multiplier, max_capital_allocation_percent
    ]

    if not all(math.isfinite(float(v)) for v in values):
        raise ValueError("Inputs must be finite numbers.")

    if entry_price <= 0 or atr <= 0 or capital <= 0:
        raise ValueError("Entry, ATR and capital must be positive.")

    if daily_loss_used < 0:
        raise ValueError("Daily loss used cannot be negative.")

    if risk_percent is None:
        risk_percent = RISK_PROFILES[trading_style]

    if not math.isfinite(float(risk_percent)) or not 0 < risk_percent <= 100:
        raise ValueError("Invalid risk percentage.")

    if atr_multiplier <= 0:
        raise ValueError("ATR multiplier must be positive.")

    if not 0 < max_capital_allocation_percent <= 100:
        raise ValueError("Invalid capital allocation percentage.")

    if not target_r_multiples:
        raise ValueError("At least one target multiple is required.")

    if any(
        not math.isfinite(float(r)) or float(r) <= 0
        for r in target_r_multiples
    ):
        raise ValueError("Target multiples must be positive.")

    # Daily loss protection
    daily_loss_limit = capital * (
        DEFAULT_MAX_DAILY_LOSS_PERCENT / 100
    )

    remaining_daily_limit = daily_loss_limit - daily_loss_used

    if remaining_daily_limit <= 0:
        return {
            "status": "REJECTED",
            "reason": "Maximum daily loss limit reached.",
            "daily_loss_limit": daily_loss_limit,
            "daily_loss_used": daily_loss_used,
        }

    # ATR-based stop loss
    stop_distance = atr * atr_multiplier

    if direction == "BUY":
        stop_loss = entry_price - stop_distance
    else:
        stop_loss = entry_price + stop_distance

    if stop_loss <= 0:
        raise ValueError("Calculated stop loss must be positive.")

    risk_per_share = stop_distance

    # Per-trade risk budget, capped by remaining daily limit
    requested_risk_budget = capital * (risk_percent / 100)

    risk_budget = min(
        requested_risk_budget,
        remaining_daily_limit
    )

    quantity_by_risk = math.floor(
        risk_budget / risk_per_share
    )

    allocation_limit = capital * (
        max_capital_allocation_percent / 100
    )

    quantity_by_capital = math.floor(
        allocation_limit / entry_price
    )

    quantity = min(quantity_by_risk, quantity_by_capital)

    if quantity <= 0:
        return {
            "status": "REJECTED",
            "reason": "Insufficient capital or remaining risk budget.",
            "risk_budget": risk_budget,
            "stop_loss": stop_loss,
        }

    position_value = quantity * entry_price
    planned_risk = quantity * risk_per_share

    targets = {}

    for index, multiple in enumerate(target_r_multiples, start=1):

        if direction == "BUY":
            target_price = entry_price + risk_per_share * multiple
        else:
            target_price = entry_price - risk_per_share * multiple

        targets[f"target_{index}"] = {
            "price": round(target_price, 2),
            "reward_multiple": multiple,
            "potential_profit": round(
                quantity * abs(target_price - entry_price), 2
            ),
        }

    return {
        "status": "APPROVED_FOR_REVIEW",
        "trading_style": trading_style,
        "direction": direction,
        "entry_price": entry_price,
        "stop_loss": round(stop_loss, 2),
        "atr": atr,
        "atr_multiplier": atr_multiplier,
        "risk_per_share": round(risk_per_share, 2),
        "capital": capital,
        "risk_percent": risk_percent,
        "risk_budget": round(risk_budget, 2),
        "quantity": quantity,
        "position_value": round(position_value, 2),
        "quantity_by_risk": quantity_by_risk,
        "quantity_by_capital": quantity_by_capital,
        "planned_risk": round(planned_risk, 2),
        "daily_loss_limit": daily_loss_limit,
        "daily_loss_used": daily_loss_used,
        "remaining_daily_limit_after_trade": round(
            remaining_daily_limit - planned_risk, 2
        ),
        "capital_utilized_percent": round(
            position_value / capital * 100, 2
        ),
        "targets": targets,
    }
