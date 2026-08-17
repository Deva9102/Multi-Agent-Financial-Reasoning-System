import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("FINNHUB_API_KEY")

def get_quote(ticker):
    """
    Fetches the current price quote for a given stock ticker from Finnhub.
    Returns a dictionary with the current price and extra info.
    """
    response = requests.get(
        "https://finnhub.io/api/v1/quote",
        params={"symbol": ticker, "token": api_key}
    )
    data = response.json()

    # Check for an all-zero response which indicates the ticker is not recognized
    if data["c"] == 0 and data["h"] == 0 and data["l"] == 0:
        raise ValueError(f"Ticker '{ticker}' not recognized by Finnhub (all-zero response)")

    return {
        "ticker": ticker,
        "current_price": data["c"],
        "high_today": data["h"],
        "low_today": data["l"],
        "previous_close": data["pc"]
    }
