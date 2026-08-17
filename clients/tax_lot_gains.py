import json
from finnhub_client import get_quote


def compute_gains(lots_path: str = "data/output/tax_lots_from_plaid.json"):
    with open(lots_path) as f:
        lots = json.load(f)

    # Cache Finnhub prices so we don't hammer the API with repeated requests for the same ticker
    price_cache = {}
    results = []

    for lot in lots:
        ticker = lot.get("ticker")
        quantity = lot.get("quantity")
        cost_basis = lot.get("cost_basis")

        result = {
            "institution_lot_id": lot.get("institution_lot_id"),
            "ticker": ticker,
            "security_name": lot.get("security_name"),
            "quantity": quantity,
            "cost_basis": cost_basis,
            "position_type": lot.get("position_type"),
            "purchase_date": lot.get("purchase_date"),
        }

        # Check for missing fields that are required to compute gain/loss
        missing_fields = []
        if quantity is None:
            missing_fields.append("quantity")
        if cost_basis is None:
            missing_fields.append("cost_basis")
        if ticker is None:
            missing_fields.append("ticker")

        if missing_fields:
            result["status"] = "incomplete_data"
            result["reason"] = f"Missing {', '.join(missing_fields)} - cannot compute gain"
            results.append(result)
            print(f"  {result['institution_lot_id']} ({ticker}): SKIPPED - missing {', '.join(missing_fields)}")
            continue

        # Fetch and cache a real live price for this ticker
        if ticker not in price_cache:
            try:
                quote = get_quote(ticker)
                price_cache[ticker] = quote["current_price"]
            except Exception as e:
                price_cache[ticker] = None
                print(f"  Could not fetch Finnhub price for {ticker}: {e}")

        current_price = price_cache[ticker]

        if current_price is None:
            result["status"] = "no_price_available"
            result["reason"] = f"Finnhub has no quote for ticker '{ticker}' (may not be a supported equity)"
            results.append(result)
            print(f"  {result['institution_lot_id']} ({ticker}): SKIPPED - no Finnhub price")
            continue

        # Compute gain/loss using live price and cost basis
        current_value = round(quantity * current_price, 2)
        gain = round(current_value - cost_basis, 2)
        gain_pct = round((gain / abs(cost_basis)) * 100, 2) if cost_basis != 0 else None

        result.update({
            "status": "ok",
            "current_price_live": current_price,
            "current_value_live": current_value,
            "gain_live": gain,
            "gain_pct_live": gain_pct,
        })
        results.append(result)

        print(f"  {result['institution_lot_id']} ({ticker}, {lot.get('position_type')}): "
              f"qty {quantity}, cost basis ${cost_basis}, live price ${current_price}, "
              f"live value ${current_value}, gain ${gain} ({gain_pct}%)")

    with open("data/output/tax_lot_gains_live.json", "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nSaved {len(results)} lot results to tax_lot_gains_live.json")
    return results

if __name__ == "__main__":
    print("Computing real gain/loss using live Finnhub prices...\n")
    compute_gains()