"""
MCP server for the Personal Finance Command Center.

Exposes 4 tools to agents:
  - get_transactions        (wraps plaid_client.py)
  - categorize_transaction  (wraps normalize.py's category logic)
  - get_market_price        (wraps finnhub_client.py)
  - calculate_tax_lot_gain  (wraps tax_lot_gains.py)
"""

import json
import os

from mcp.server.mcpserver import MCPServer
from finnhub_client import get_quote
from normalize import fallback_category

mcp = MCPServer("personal-finance-command-center")


@mcp.tool()
def get_transactions() -> list[dict]:
    """
    Get the normalized list of transactions for the test persona,
    including any injected anomalies. Reads from the pre-built
    normalized_transactions.json file created in Step 1a.
    """
    with open("normalized_transactions.json", "r") as f:
        return json.load(f)


@mcp.tool()
def categorize_transaction(transaction_id: str) -> dict:
    """
    Get the category for a specific transaction by its transaction_id.
    Looks it up from the already-normalized transaction list.

    Args:
        transaction_id: The Plaid transaction_id to categorize
    """
    with open("normalized_transactions.json", "r") as f:
        transactions = json.load(f)

    for txn in transactions:
        if txn["transaction_id"] == transaction_id:
            return {
                "transaction_id": transaction_id,
                "category": txn["category"],
                "category_source": txn["category_source"],
            }

    return {"error": f"transaction_id '{transaction_id}' not found"}


@mcp.tool()
def get_market_price(ticker: str) -> dict:
    """
    Get the current live market price for a stock ticker.

    Args:
        ticker: Stock ticker symbol, e.g. 'AAPL', 'EWZ', 'SBSI'
    """
    try:
        return get_quote(ticker)
    except ValueError as e:
        return {"error": str(e)}

@mcp.tool()
def calculate_tax_lot_gain(institution_lot_id: str) -> dict:
    """
    Get the gain/loss calculation for a specific tax lot, computed using
    real cost basis from Plaid Investments and a live price from Finnhub.

    Args:
        institution_lot_id: The lot ID, e.g. 'EWZ-LONG-001', 'SBSI-LONG-002'
    """
    with open("tax_lot_gains_live.json", "r") as f:
        lots = json.load(f)

    for lot in lots:
        if lot["institution_lot_id"] == institution_lot_id:
            return lot

    return {"error": f"institution_lot_id '{institution_lot_id}' not found"}


if __name__ == "__main__":
    print("Starting MCP server: personal-finance-command-center")
    print("Tools available: get_transactions, categorize_transaction, get_market_price, calculate_tax_lot_gain")
    print("Waiting for a client to connect... (Ctrl+C to stop)")
    mcp.run()