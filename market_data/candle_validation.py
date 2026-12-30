
import pandas as pd


NSE_TIMEZONE = "Asia/Kolkata"

SUPPORTED_INTERVALS = {
    "1m": pd.Timedelta(minutes=1),
    "1min": pd.Timedelta(minutes=1),
    "5m": pd.Timedelta(minutes=5),
    "5min": pd.Timedelta(minutes=5),
    "15m": pd.Timedelta(minutes=15),
    "15min": pd.Timedelta(minutes=15),
    "30m": pd.Timedelta(minutes=30),
    "30min": pd.Timedelta(minutes=30),
    "60m": pd.Timedelta(minutes=60),
    "60min": pd.Timedelta(minutes=60),
    "1d": None,
    "1day": None,
}

REQUIRED_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]

MARKET_OPEN = pd.Timedelta(hours=9, minutes=15)
MARKET_CLOSE = pd.Timedelta(hours=15, minutes=30)


def _normalise_time(value) -> pd.Timestamp:
    timestamp = pd.Timestamp(value)

    if timestamp.tzinfo is None:
        return timestamp.tz_localize(NSE_TIMEZONE)

    return timestamp.tz_convert(NSE_TIMEZONE)


def _validate_structure(data: pd.DataFrame) -> pd.DataFrame:
    if data is None or data.empty:
        raise ValueError("Market data is empty.")

    if not isinstance(data.index, pd.DatetimeIndex):
        raise ValueError("Data must have a DatetimeIndex.")

    missing = [
        column for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if data.index.has_duplicates:
        raise ValueError("Duplicate candle timestamps detected.")

    if not data.index.is_monotonic_increasing:
        raise ValueError("Candle timestamps must be chronological.")

    result = data.copy()

    if result.index.tz is None:
        result.index = result.index.tz_localize(NSE_TIMEZONE)
    else:
        result.index = result.index.tz_convert(NSE_TIMEZONE)

    result = result.dropna(subset=REQUIRED_COLUMNS)

    if result.empty:
        raise ValueError("No valid OHLCV candles available.")

    invalid_prices = (
        (result[["Open", "High", "Low", "Close"]] <= 0).any(axis=1)
        | (result["High"] < result["Low"])
        | (result["High"] < result[["Open", "Close"]].max(axis=1))
        | (result["Low"] > result[["Open", "Close"]].min(axis=1))
    )

    invalid_volume = result["Volume"] < 0

    if invalid_prices.any():
        raise ValueError("Invalid OHLC price values detected.")

    if invalid_volume.any():
        raise ValueError("Negative volume values detected.")

    return result


def get_completed_candles(
    data: pd.DataFrame,
    interval: str = "5min",
    now=None,
) -> pd.DataFrame:
    """
    Validate and return completed NSE candles.

    Supported intervals:
    1m, 5m, 15m, 30m, 60m and 1d.

    Intraday timestamps are treated as candle start times.
    Daily candles are treated as session-date labels.

    Note:
    This function does not independently verify NSE holidays
    or special trading sessions.
    """

    interval_key = interval.lower().strip()

    if interval_key not in SUPPORTED_INTERVALS:
        raise ValueError(
            f"Unsupported interval: {interval}. "
            f"Supported intervals: 1m, 5m, 15m, 30m, 60m, 1d"
        )

    current_time = (
        pd.Timestamp.now(tz=NSE_TIMEZONE)
        if now is None
        else _normalise_time(now)
    )

    result = _validate_structure(data)

    # Daily candles use their session date, not a 24-hour duration.
    if interval_key in ("1d", "1day"):
        current_date = current_time.date()

        # Today's daily candle is accepted only after the regular
        # NSE session has ended.
        session_finished = current_time.time() >= pd.Timestamp(
            "15:30"
        ).time()

        completed = result.loc[
            (result.index.date < current_date)
            | (
                (result.index.date == current_date)
                & session_finished
            )
        ].copy()

    else:
        duration = SUPPORTED_INTERVALS[interval_key]

        candle_end = result.index + duration

        market_open = result.index.normalize() + MARKET_OPEN
        market_close = result.index.normalize() + MARKET_CLOSE

        valid_session = (
            (result.index >= market_open)
            & (candle_end <= market_close)
        )

        completed = result.loc[
            valid_session & (candle_end <= current_time)
        ].copy()

    if completed.empty:
        raise ValueError("No completed valid candles available.")

    return completed
