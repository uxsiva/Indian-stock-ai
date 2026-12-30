
import os
from dotenv import load_dotenv
from growwapi import GrowwAPI

load_dotenv()

api_key = os.getenv("GROWW_API_KEY")
api_secret = os.getenv("GROWW_API_SECRET")

if not api_key or not api_secret:
    raise ValueError("Groww credentials missing")

print("Generating access token...")

token = GrowwAPI.get_access_token(
    api_key=api_key,
    secret=api_secret
)

groww = GrowwAPI(token)

print("\nTesting Groww API endpoints...\n")

tests = {
    "LTP": lambda: groww.get_ltp(
        segment=groww.SEGMENT_CASH,
        exchange_trading_symbols="NSE_RELIANCE"
    ),
    "QUOTE": lambda: groww.get_quote(
        exchange=groww.EXCHANGE_NSE,
        segment=groww.SEGMENT_CASH,
        trading_symbol="RELIANCE"
    ),
    "OHLC": lambda: groww.get_ohlc(
        segment=groww.SEGMENT_CASH,
        exchange_trading_symbols="NSE_RELIANCE"
    )
}

for name, test in tests.items():
    try:
        result = test()
        print(f"{name}: SUCCESS")
        print(result)
    except Exception as error:
        print(f"{name}: FAILED")
        print(type(error).__name__, str(error))
    print("-" * 40)
