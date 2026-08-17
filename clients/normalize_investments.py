import json
from plaid_investments import get_holdings


def normalize_investments(access_token):
    response = get_holdings(access_token)

    # Build a lookup: security_id -> {ticker, name}
    security_lookup = {
        s["security_id"]: {"ticker": s.get("ticker_symbol"), "name": s.get("name")}
        for s in response["securities"]}

    normalized_lots = []

    for holding in response["holdings"]:
        security_id = holding["security_id"]
        security_info = security_lookup.get(security_id, {})

        for lot in holding.get("tax_lots", []):
            normalized_lots.append({
                "institution_lot_id": lot.get("institution_lot_id"),
                "ticker": security_info.get("ticker"),
                "security_name": security_info.get("name"),
                "quantity": lot.get("quantity"),
                "purchase_price": lot.get("purchase_price"),
                "cost_basis": lot.get("cost_basis"),
                "current_value": lot.get("current_value"),
                "position_type": str(lot.get("position_type")) if lot.get("position_type") else None,
                "purchase_date": str(lot.get("original_purchase_datetime")) if lot.get("original_purchase_datetime") else None,
            })

    return normalized_lots

if __name__ == "__main__":
    with open("investments_access_token.txt") as f:
        token = f.read().strip()

    lots = normalize_investments(token)

    print(f"Found {len(lots)} tax lots across all holdings:\n")
    for lot in lots:
        print(f"  {lot['institution_lot_id']} | {lot['ticker']} ({lot['security_name']}) | "
              f"qty: {lot['quantity']} | cost_basis: {lot['cost_basis']} | "
              f"current_value: {lot['current_value']} | {lot['position_type']} | {lot['purchase_date']}")

    with open("data/output/tax_lots_from_plaid.json", "w") as f:
        json.dump(lots, f, indent=2)
    print(f"\nSaved to tax_lots_from_plaid.json")