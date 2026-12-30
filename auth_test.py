
import os
from dotenv import load_dotenv
from growwapi import GrowwAPI

# Read credentials from the private .env file
load_dotenv()

api_key = os.getenv("GROWW_API_KEY")
api_secret = os.getenv("GROWW_API_SECRET")

if not api_key or not api_secret:
    raise ValueError("Groww API credentials are missing. Check your .env file.")

print("Connecting to Groww...")

try:
    # Generate an access token
    access_token = GrowwAPI.get_access_token(
        api_key=api_key,
        secret=api_secret
    )

    # Connect to Groww
    groww = GrowwAPI(access_token)

    # Verify the connection using account profile
    profile = groww.get_user_profile()

    print("\nGroww authentication successful!")
    print("Account profile retrieved successfully.")
    print("NSE enabled:", profile.get("nse_enabled"))
    print("BSE enabled:", profile.get("bse_enabled"))
    print("Trading execution: Not exposed by this test.")

except Exception as error:
    print("\nGroww connection failed.")
    print("Error type:", type(error).__name__)
    print("Error:", str(error))
