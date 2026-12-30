
import os
from dotenv import load_dotenv
from growwapi import GrowwAPI

# Load private credentials
load_dotenv()

api_key = os.getenv("GROWW_API_KEY")
api_secret = os.getenv("GROWW_API_SECRET")

if not api_key or not api_secret:
    raise ValueError("Groww credentials are missing.")

print("Connecting to Groww...")

# Generate access token
access_token = GrowwAPI.get_access_token(
    api_key=api_key,
    secret=api_secret
)

# Initialize Groww
groww = GrowwAPI(access_token)

print("Connected. Fetching live market prices...\n")

# Fetch NIFTY 50 and Reliance prices
prices = groww.get_ltp(
    segment=groww.SEGMENT_CASH,
    exchange_trading_symbols=(
        "NSE_NIFTY",
        "NSE_RELIANCE"
    )
)

print("LIVE MARKET DATA")
print("----------------")

for symbol, price in prices.items():
    print(f"{symbol}: ₹{price}")

print("\nLive data test completed.")
print("Trading execution: Disabled.")
