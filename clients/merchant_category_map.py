CATEGORIES = [
    "groceries",
    "dining",
    "subscriptions",
    "utilities",
    "transport",
    "entertainment",
    "healthcare",
    "shopping",
    "income",
    "transfers",
]

MERCHANT_KEYWORDS = {
    "whole foods": "groceries",
    "trader joe": "groceries",
    "safeway": "groceries",
    "kroger": "groceries",
    "walmart": "groceries",
    "netflix": "subscriptions",
    "spotify": "subscriptions",
    "hulu": "subscriptions",
    "uber": "transport",
    "lyft": "transport",
    "shell": "transport",
    "starbucks": "dining",
    "chipotle": "dining",
    "mcdonald's": "dining",
    "doordash": "dining",
    "amc": "entertainment",
    "cvs": "healthcare",
    "walgreens": "healthcare",
    "amazon": "shopping",
    "target": "shopping",
    "payroll": "income",
    "venmo": "transfers",
    "electronics superstore": "shopping",
    "wire transfer": "transfers",
}


def fallback_category(description: str) -> str:
    """
    Looks for a known merchant keyword inside the transaction description.
    Returns 'uncategorized' if nothing matches.
    """
    description_lower = description.lower()
    for keyword, category in MERCHANT_KEYWORDS.items():
        if keyword in description_lower:
            return category
    return "uncategorized"