import json
from merchant_category_map import fallback_category


def normalize_transaction(raw_txn: dict) -> dict:
    """
    Converts one raw Plaid transaction dict into our normalized schema.
    """
    merchant_name = raw_txn.get("merchant_name") or raw_txn.get("name", "Unknown merchant")
    raw_description = raw_txn.get("name", merchant_name)

    plaid_category = None
    if raw_txn.get("personal_finance_category"):
        plaid_category = raw_txn["personal_finance_category"].get("primary", "").lower()
    elif raw_txn.get("category"):
        plaid_category = raw_txn["category"][0].lower() if raw_txn["category"] else None

    category = plaid_category if plaid_category else fallback_category(raw_description)

    return {
        "transaction_id": raw_txn["transaction_id"],
        "merchant": merchant_name,
        "amount": raw_txn["amount"],
        "date": str(raw_txn.get("date") or raw_txn.get("datetime", "")),
        "raw_description": raw_description,
        "account_id": raw_txn.get("account_id", "unknown"),
        "category": category,
        "category_source": "plaid" if plaid_category else "fallback_lookup",
    }

def normalize_all(
    input_path: str = "data/output/transactions_raw.json",
    output_path: str = "data/output/normalized_transactions.json",) -> list[dict]:
    with open(input_path, "r") as f:
        raw_transactions = json.load(f)
    normalized = [normalize_transaction(txn) for txn in raw_transactions]

    with open(output_path, "w") as f:
        json.dump(normalized, f, indent=2)

    fallback_count = sum(1 for t in normalized if t["category_source"] == "fallback_lookup")
    uncategorized_count = sum(1 for t in normalized if t["category"] == "uncategorized")

    print(f"Normalized {len(normalized)} transactions -> {output_path}")
    print(f"  {fallback_count} used the fallback lookup table")
    if uncategorized_count:
        print(f"  WARNING: {uncategorized_count} still 'uncategorized' - "
              f"add these merchants to merchant_category_map.py")

    return normalized

if __name__ == "__main__":
    normalize_all()