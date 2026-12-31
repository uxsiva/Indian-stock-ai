
import pandas as pd

from market_data.data_fetcher import get_historical_data
from market_data.indicators import calculate_indicators


SECTOR_INDICES = {
    "BANK": "^NSEBANK",
    "IT": "^CNXIT",
    "AUTO": "^CNXAUTO",
    "PHARMA": "^CNXPHARMA",
    "FMCG": "^CNXFMCG",
    "METAL": "^CNXMETAL",
}


def analyse_sector(sector: str) -> dict:
    """Analyse the technical strength of an NSE sector index."""

    if sector not in SECTOR_INDICES:
        raise ValueError(f"Unsupported sector: {sector}")

    df = get_historical_data(
        SECTOR_INDICES[sector],
        period="6mo",
        interval="1d",
    )

    if df is None or df.empty:
        raise ValueError(f"No data available for {sector}")

    df = calculate_indicators(df)

    latest = df.iloc[-1]
    previous = df.iloc[-2]

    required = ["Close", "EMA_9", "EMA_21", "RSI_14"]

    if latest[required].isna().any():
        raise ValueError(f"Insufficient indicator data for {sector}")

    if pd.isna(previous["Close"]) or previous["Close"] == 0:
        raise ValueError(f"Insufficient previous data for {sector}")

    daily_change = (
        (latest["Close"] - previous["Close"])
        / previous["Close"]
    ) * 100

    if (
        latest["Close"] > latest["EMA_9"]
        and latest["EMA_9"] > latest["EMA_21"]
        and latest["RSI_14"] > 50
    ):
        strength = "STRONG"

    elif (
        latest["Close"] < latest["EMA_9"]
        and latest["EMA_9"] < latest["EMA_21"]
        and latest["RSI_14"] < 50
    ):
        strength = "WEAK"

    else:
        strength = "NEUTRAL"

    return {
        "Sector": sector,
        "Strength": strength,
        "Close": round(float(latest["Close"]), 2),
        "Daily_Change_Percent": round(float(daily_change), 2),
        "RSI_14": round(float(latest["RSI_14"]), 2),
        "EMA_9": round(float(latest["EMA_9"]), 2),
        "EMA_21": round(float(latest["EMA_21"]), 2),
        "Timestamp": str(df.index[-1]),
    }


def analyse_all_sectors() -> dict:
    """Analyse all configured NSE sector indices."""

    results = []
    errors = []

    for sector in SECTOR_INDICES:
        try:
            print(f"Analysing {sector} sector...")
            results.append(analyse_sector(sector))

        except Exception as e:
            errors.append({
                "Sector": sector,
                "Error": str(e),
            })

    priority = {
        "STRONG": 0,
        "NEUTRAL": 1,
        "WEAK": 2,
    }

    results.sort(
        key=lambda x: (
            priority[x["Strength"]],
            -x["Daily_Change_Percent"],
        )
    )

    return {
        "Total_Sectors": len(SECTOR_INDICES),
        "Successful": len(results),
        "Failed": len(errors),
        "Results": results,
        "Errors": errors,
        "Data_Source": "Yahoo Finance via yfinance",
        "Live_Data_Verified": False,
    }
