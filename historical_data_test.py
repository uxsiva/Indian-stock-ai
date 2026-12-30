
import yfinance as yf

print("Connecting to Yahoo Finance...")

stock = yf.Ticker("RELIANCE.NS")

data = stock.history(
    period="5d",
    interval="1d"
)

# Remove incomplete candles
data = data.dropna(
    subset=["Open", "High", "Low", "Close"]
)

if data.empty:
    print("No valid market data received.")
else:
    print("\nRELIANCE INDUSTRIES - VALID HISTORICAL DATA")

    print(
        data[["Open", "High", "Low", "Close", "Volume"]]
    )

    print("\nValid data retrieval successful!")
    print("Number of valid candles:", len(data))
