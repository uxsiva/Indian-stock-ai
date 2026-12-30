import pandas as pd
from mcp.server import MCPServer
from market_data.data_fetcher import get_historical_data
from market_data.indicators import calculate_indicators

mcp = MCPServer(
    "Indian Stock Market AI",
    version="0.1.0"
)


@mcp.tool()
def get_server_status() -> dict:
    """Check whether the Indian Stock Market MCP server is running."""
    return {
        "status": "running",
        "server": "Indian Stock Market AI",
        "version": "0.1.0",
        "market_data": "Yahoo Finance historical data connected",
        "trading_execution": "Disabled"
    }


@mcp.tool()
def get_market_overview() -> dict:
    """Check the Indian stock market data connection status."""
    return {
        "market": "Indian Stock Market",
        "indices": ["NIFTY 50", "BANK NIFTY", "SENSEX"],
        "data_status": "Historical stock data available via Yahoo Finance",
        "trading_execution": "Disabled"
    }


@mcp.tool()
def get_stock_historical_data(
    symbol: str,
    period: str = "1mo",
    interval: str = "1d"
) -> dict:
    """Retrieve historical OHLCV data for an NSE stock."""

    data = get_historical_data(
        symbol=symbol,
        period=period,
        interval=interval
    )

    data = data.tail(10).copy()

    candles = []

    for timestamp, row in data.iterrows():
        candles.append({
            "date": timestamp.isoformat(),
            "open": round(float(row["Open"]), 2),
            "high": round(float(row["High"]), 2),
            "low": round(float(row["Low"]), 2),
            "close": round(float(row["Close"]), 2),
            "volume": int(row["Volume"])
        })

    return {
        "symbol": symbol.upper(),
        "source": "Yahoo Finance",
        "interval": interval,
        "candles_returned": len(candles),
        "data": candles,
        "trading_execution": "Disabled"
    }

@mcp.tool()
def get_stock_technical_analysis(
    symbol: str,
    period: str = "1y",
    interval: str = "1d"
) -> dict:
    """Calculate technical indicators for an NSE stock."""

    historical_data = get_historical_data(
        symbol=symbol,
        period=period,
        interval=interval
    )

    analysis = calculate_indicators(historical_data)

    latest = analysis.iloc[-1]

    return {
        "symbol": symbol.upper(),
        "source": "Yahoo Finance",
        "latest_date": analysis.index[-1].isoformat(),
        "close": round(float(latest["Close"]), 2),
        "indicators": {
            "SMA_20": round(float(latest["SMA_20"]), 2) if pd.notna(latest["SMA_20"]) else None,
            "SMA_50": round(float(latest["SMA_50"]), 2) if pd.notna(latest["SMA_50"]) else None,
            "SMA_200": round(float(latest["SMA_200"]), 2) if pd.notna(latest["SMA_200"]) else None,
            "EMA_9": round(float(latest["EMA_9"]), 2),
            "EMA_21": round(float(latest["EMA_21"]), 2),
            "RSI_14": round(float(latest["RSI_14"]), 2),
            "MACD": round(float(latest["MACD"]), 2),
            "MACD_Signal": round(float(latest["MACD_Signal"]), 2),
            "MACD_Histogram": round(float(latest["MACD_Histogram"]), 2),
            "BB_Upper": round(float(latest["BB_Upper"]), 2),
            "BB_Middle": round(float(latest["BB_Middle"]), 2),
            "BB_Lower": round(float(latest["BB_Lower"]), 2),
            "ATR_14": round(float(latest["ATR_14"]), 2)
        },
        "trading_execution": "Disabled"
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
