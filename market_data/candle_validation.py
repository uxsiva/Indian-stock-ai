
import pandas as pd


def get_completed_candles(
    data: pd.DataFrame,
    interval: str = "5min",
    now=None,
) -> pd.DataFrame:
    """
    Remove unfinished intraday candles.

    Yahoo Finance candle timestamps represent candle start times.
    A candle is complete only when its end time has passed.
    """

    if data.empty:
        raise ValueError("Market data is empty.")

    if not isinstance(data.index, pd.DatetimeIndex):
        raise ValueError("Data must have a DatetimeIndex.")

    if data.index.has_duplicates:
        raise ValueError("Duplicate candle timestamps detected.")

    if not data.index.is_monotonic_increasing:
        raise ValueError("Candle timestamps must be chronological.")

    duration = pd.Timedelta(interval)

    if duration <= pd.Timedelta(0):
        raise ValueError("Invalid candle interval.")

    # Assume NSE timezone if timestamps are timezone-naive.
    if data.index.tz is None:
        data = data.copy()
        data.index = data.index.tz_localize("Asia/Kolkata")
    else:
        data = data.copy()
        data.index = data.index.tz_convert("Asia/Kolkata")

    if now is None:
        current_time = pd.Timestamp.now(tz="Asia/Kolkata")
    else:
        current_time = pd.Timestamp(now)

        if current_time.tzinfo is None:
            current_time = current_time.tz_localize("Asia/Kolkata")
        else:
            current_time = current_time.tz_convert("Asia/Kolkata")

    candle_end_times = data.index + duration

    completed = data.loc[candle_end_times <= current_time].copy()

    if completed.empty:
        raise ValueError("No completed candles available.")

    return completed
