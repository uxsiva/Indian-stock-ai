
import math
import pandas as pd


DEFAULT_CAPITAL = 200000.0
DEFAULT_RISK_PERCENT = 0.75
DEFAULT_MAX_DAILY_LOSS_PERCENT = 2.0
DEFAULT_ATR_MULTIPLIER = 1.5
DEFAULT_TARGET_R = 2.0
DEFAULT_MAX_ALLOCATION_PERCENT = 100.0


def run_backtest(
    data: pd.DataFrame,
    capital: float = DEFAULT_CAPITAL,
    risk_percent: float = DEFAULT_RISK_PERCENT,
    max_daily_loss_percent: float = DEFAULT_MAX_DAILY_LOSS_PERCENT,
    atr_multiplier: float = DEFAULT_ATR_MULTIPLIER,
    target_r: float = DEFAULT_TARGET_R,
    max_allocation_percent: float = DEFAULT_MAX_ALLOCATION_PERCENT,
    cost_bps_per_side: float = 0.0,
    slippage_bps_per_side: float = 0.0,
) -> dict:
    """
    Intraday candle-by-candle backtester.

    Entry:
        Next candle Open.

    Stop loss:
        ATR multiplied by atr_multiplier.

    Daily protection:
        Stops new entries when the daily loss budget
        is exhausted by realised losses or reserved risk.

    Both stop and target touched:
        Stop loss is assumed first.

    Trading execution:
        Simulation only. No broker orders are placed.
    """

    required = [
        "Open", "High", "Low",
        "Close", "ATR_14", "Signal"
    ]

    if data.empty:
        raise ValueError("Backtest data is empty.")

    missing = [col for col in required if col not in data.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    if not isinstance(data.index, pd.DatetimeIndex):
        raise ValueError("Data must have a DatetimeIndex.")

    if data.index.has_duplicates or not data.index.is_monotonic_increasing:
        raise ValueError("Timestamps must be unique and chronological.")

    numeric_inputs = [
        capital,
        risk_percent,
        max_daily_loss_percent,
        atr_multiplier,
        target_r,
        max_allocation_percent,
        cost_bps_per_side,
        slippage_bps_per_side,
    ]

    if not all(math.isfinite(float(v)) for v in numeric_inputs):
        raise ValueError("All parameters must be finite numbers.")

    if capital <= 0:
        raise ValueError("Capital must be positive.")

    if not 0 < risk_percent <= 100:
        raise ValueError("Risk percentage must be between 0 and 100.")

    if not 0 < max_daily_loss_percent <= 100:
        raise ValueError("Daily loss percentage must be between 0 and 100.")

    if atr_multiplier <= 0 or target_r <= 0:
        raise ValueError("ATR multiplier and target R must be positive.")

    if not 0 < max_allocation_percent <= 100:
        raise ValueError("Allocation must be between 0 and 100.")

    if cost_bps_per_side < 0 or slippage_bps_per_side < 0:
        raise ValueError("Costs and slippage cannot be negative.")

    df = data.copy()

    numeric_columns = [
        "Open", "High", "Low", "Close", "ATR_14"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if df[numeric_columns].isna().any().any():
        raise ValueError("OHLC or ATR data contains missing values.")

    if (df[["Open", "High", "Low", "Close"]] <= 0).any().any():
        raise ValueError("OHLC prices must be positive.")

    if (df["ATR_14"] <= 0).any():
        raise ValueError("ATR must be positive.")

    if (
        (df["High"] < df[["Open", "Close", "Low"]].max(axis=1))
        | (df["Low"] > df[["Open", "Close", "High"]].min(axis=1))
    ).any():
        raise ValueError("Invalid OHLC candle structure.")

    if not df["Signal"].isin(["BUY", "SELL", "WAIT"]).all():
        raise ValueError("Signal must be BUY, SELL or WAIT.")

    # Convert timestamps to Indian market timezone.
    if df.index.tz is None:
        df.index = df.index.tz_localize("Asia/Kolkata")
    else:
        df.index = df.index.tz_convert("Asia/Kolkata")

    starting_capital = float(capital)
    equity = starting_capital

    risk_fraction = risk_percent / 100
    daily_loss_fraction = max_daily_loss_percent / 100
    allocation_fraction = max_allocation_percent / 100

    cost_rate = cost_bps_per_side / 10000
    slippage_rate = slippage_bps_per_side / 10000

    trades = []
    daily_results = []

    position = None
    pending_signal = None

    current_day = None
    day_start_equity = equity
    daily_realised_pnl = 0.0
    daily_entries_blocked = False

    def close_position(timestamp, market_exit, reason):
        nonlocal equity
        nonlocal position
        nonlocal daily_realised_pnl

        direction = position["direction"]
        entry = position["entry"]
        quantity = position["quantity"]

        # Apply adverse slippage to exit.
        if direction == "BUY":
            exit_price = market_exit * (1 - slippage_rate)
            gross_pnl = (exit_price - entry) * quantity
        else:
            exit_price = market_exit * (1 + slippage_rate)
            gross_pnl = (entry - exit_price) * quantity

        entry_cost = entry * quantity * cost_rate
        exit_cost = exit_price * quantity * cost_rate

        total_cost = entry_cost + exit_cost
        net_pnl = gross_pnl - total_cost

        equity += net_pnl
        daily_realised_pnl += net_pnl

        trades.append({
            "entry_time": position["entry_time"],
            "exit_time": timestamp,
            "direction": direction,
            "entry_price": entry,
            "exit_price": exit_price,
            "quantity": quantity,
            "stop_loss": position["stop"],
            "target": position["target"],
            "exit_reason": reason,
            "gross_pnl": gross_pnl,
            "estimated_cost": total_cost,
            "net_pnl": net_pnl,
            "risk_budget": position["risk_budget"],
            "initial_risk": position["initial_risk"],
            "R_multiple": (
                net_pnl / position["initial_risk"]
                if position["initial_risk"] > 0 else 0
            ),
            "capital_after_trade": equity,
        })

        position = None

    for i in range(len(df)):

        timestamp = df.index[i]
        row = df.iloc[i]
        trading_day = timestamp.date()

        # Handle new trading session.
        if current_day != trading_day:

            if position is not None:
                previous_row = df.iloc[i - 1]

                close_position(
                    df.index[i - 1],
                    float(previous_row["Close"]),
                    "SESSION_END",
                )

            if current_day is not None:
                daily_results.append({
                    "date": str(current_day),
                    "starting_equity": day_start_equity,
                    "realised_pnl": daily_realised_pnl,
                    "ending_equity": equity,
                    "daily_loss_limit": (
                        day_start_equity * daily_loss_fraction
                    ),
                })

            current_day = trading_day
            day_start_equity = equity
            daily_realised_pnl = 0.0
            daily_entries_blocked = False
            pending_signal = None

        # Calculate remaining daily loss allowance.
        daily_loss_limit = (
            day_start_equity * daily_loss_fraction
        )

        daily_loss_used = max(0.0, -daily_realised_pnl)

        remaining_daily_risk = (
            daily_loss_limit - daily_loss_used
        )

        if remaining_daily_risk <= 0:
            daily_entries_blocked = True

        # Enter at next candle's Open.
        if position is None and pending_signal is not None:

            signal = pending_signal
            pending_signal = None

            if (
                signal["day"] == trading_day
                and not daily_entries_blocked
            ):

                market_entry = float(row["Open"])
                direction = signal["direction"]

                # Apply adverse entry slippage.
                if direction == "BUY":
                    entry = market_entry * (1 + slippage_rate)
                else:
                    entry = market_entry * (1 - slippage_rate)

                stop_distance = signal["atr"] * atr_multiplier

                if direction == "BUY":
                    stop = entry - stop_distance
                    target = entry + stop_distance * target_r
                else:
                    stop = entry + stop_distance
                    target = entry - stop_distance * target_r

                if stop > 0:

                    risk_budget = min(
                        equity * risk_fraction,
                        remaining_daily_risk,
                    )

                    quantity_by_risk = math.floor(
                        risk_budget / stop_distance
                    )

                    quantity_by_capital = math.floor(
                        equity * allocation_fraction / entry
                    )

                    quantity = min(
                        quantity_by_risk,
                        quantity_by_capital,
                    )

                    planned_risk = quantity * stop_distance

                    if (
                        quantity > 0
                        and planned_risk <= remaining_daily_risk
                    ):

                        position = {
                            "direction": direction,
                            "entry_time": timestamp,
                            "day": trading_day,
                            "entry": entry,
                            "stop": stop,
                            "target": target,
                            "quantity": quantity,
                            "risk_budget": risk_budget,
                            "initial_risk": planned_risk,
                        }

                # Check stop loss and target, including opening gaps.
        if position is not None:

            open_price = float(row["Open"])
            high = float(row["High"])
            low = float(row["Low"])

            direction = position["direction"]
            stop = position["stop"]
            target = position["target"]

            if direction == "BUY":

                # Price opened below stop or above target.
                if open_price <= stop:
                    close_position(
                        timestamp,
                        open_price,
                        "STOP_LOSS_GAP"
                    )

                elif open_price >= target:
                    close_position(
                        timestamp,
                        open_price,
                        "TARGET_GAP"
                    )

                else:
                    stop_hit = low <= stop
                    target_hit = high >= target

                    if stop_hit:
                        close_position(
                            timestamp,
                            stop,
                            "STOP_LOSS"
                        )

                    elif target_hit:
                        close_position(
                            timestamp,
                            target,
                            "TARGET"
                        )

            else:  # SELL

                if open_price >= stop:
                    close_position(
                        timestamp,
                        open_price,
                        "STOP_LOSS_GAP"
                    )

                elif open_price <= target:
                    close_position(
                        timestamp,
                        open_price,
                        "TARGET_GAP"
                    )

                else:
                    stop_hit = high >= stop
                    target_hit = low <= target

                    if stop_hit:
                        close_position(
                            timestamp,
                            stop,
                            "STOP_LOSS"
                        )

                    elif target_hit:
                        close_position(
                            timestamp,
                            target,
                            "TARGET"
                        )

        # Check daily loss after closing a trade.
        daily_loss_used = max(0.0, -daily_realised_pnl)

        if daily_loss_used >= daily_loss_limit:
            daily_entries_blocked = True

        # Queue next candle signal.
        if (
            position is None
            and pending_signal is None
            and not daily_entries_blocked
            and i < len(df) - 1
        ):

            signal = row["Signal"]
            atr = row["ATR_14"]

            if signal in ("BUY", "SELL") and atr > 0:

                pending_signal = {
                    "direction": signal,
                    "atr": float(atr),
                    "day": trading_day,
                }

        # Close at end of data.
        if i == len(df) - 1 and position is not None:

            close_position(
                timestamp,
                float(row["Close"]),
                "SESSION_END",
            )

    # Record final session.
    if current_day is not None:

        daily_results.append({
            "date": str(current_day),
            "starting_equity": day_start_equity,
            "realised_pnl": daily_realised_pnl,
            "ending_equity": equity,
            "daily_loss_limit": (
                day_start_equity * daily_loss_fraction
            ),
        })

    trades_df = pd.DataFrame(trades)
    daily_df = pd.DataFrame(daily_results)

    if trades_df.empty:

        return {
            "status": "NO_TRADES",
            "starting_capital": starting_capital,
            "ending_capital": equity,
            "net_pnl": equity - starting_capital,
            "total_trades": 0,
            "daily_results": daily_df,
            "trades": trades_df,
        }

    winners = trades_df[trades_df["net_pnl"] > 0]
    losers = trades_df[trades_df["net_pnl"] < 0]

    gross_profit = winners["net_pnl"].sum()
    gross_loss = abs(losers["net_pnl"].sum())

    equity_curve = pd.Series(
        [starting_capital]
        + trades_df["capital_after_trade"].tolist()
    )

    drawdown = (
        equity_curve / equity_curve.cummax()
    ) - 1

    profit_factor = (
        gross_profit / gross_loss
        if gross_loss > 0 else None
    )

    return {
        "status": "COMPLETED",
        "starting_capital": starting_capital,
        "ending_capital": equity,
        "net_pnl": equity - starting_capital,
        "return_percent": (
            equity / starting_capital - 1
        ) * 100,
        "risk_percent": risk_percent,
        "max_daily_loss_percent": max_daily_loss_percent,
        "total_trades": len(trades_df),
        "winning_trades": len(winners),
        "losing_trades": len(losers),
        "win_rate_percent": (
            len(winners) / len(trades_df)
        ) * 100,
        "gross_profit": gross_profit,
        "gross_loss": gross_loss,
        "profit_factor": profit_factor,
        "maximum_drawdown_percent": (
            abs(drawdown.min()) * 100
        ),
        "average_net_pnl": trades_df["net_pnl"].mean(),
        "average_R_multiple": trades_df["R_multiple"].mean(),
        "estimated_total_costs": (
            trades_df["estimated_cost"].sum()
        ),
        "daily_results": daily_df,
        "trades": trades_df,
        "trading_execution": "Disabled",
    }
