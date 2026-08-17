import os
import time
import json
import copy
import plaid
from plaid.api import plaid_api
from plaid.model.sandbox_public_token_create_request import SandboxPublicTokenCreateRequest
from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
from plaid.model.products import Products
from plaid.model.transactions_sync_request import TransactionsSyncRequest
from dotenv import load_dotenv

load_dotenv()

configuration = plaid.Configuration(
    host=plaid.Environment.Sandbox,
    api_key={
        "clientId": os.getenv("PLAID_CLIENT_ID"),
        "secret": os.getenv("PLAID_SANDBOX_SECRET"),
        }
)
api_client = plaid.ApiClient(configuration)
client = plaid_api.PlaidApi(api_client)

def create_access_token():
    """
    Creates a sandbox test bank account using Plaid's built-in persona.
    Returns an access_token we can use to pull that account's transactions.
    """
    public_token_request = SandboxPublicTokenCreateRequest(
        institution_id="ins_109508",
        initial_products=[Products("transactions")],
        options={
            "override_username": "user_transactions_dynamic",
            "override_password": "anything_works"
        }
    )
    public_token_response = client.sandbox_public_token_create(public_token_request)
    public_token = public_token_response["public_token"]

    exchange_request = ItemPublicTokenExchangeRequest(public_token=public_token)
    exchange_response = client.item_public_token_exchange(exchange_request)

    return exchange_response["access_token"]

def sync_transactions(access_token):
    """
    Pulls transactions for this access_token using Plaid's sync endpoint.
    """
    request = TransactionsSyncRequest(access_token=access_token)
    response = client.transactions_sync(request)
    return response["added"]

def inject_custom_anomalies(transactions):
    """
    Injects synthetic anomaly data into the transaction list.
    Three distinct anomaly types, each testing a different detection pattern:
      1. Duplicate charge : repetition pattern
      2. Off-hours high-value wire : compound signal (time + amount + category)
      3. Pure spending spike : amount-only outlier, nothing else unusual
    """
    injected_list = copy.deepcopy(transactions)

    if not injected_list:
        return injected_list
    base_txn = injected_list[0]

    # Injection 1: Duplicate Charge (two identical charges 5 seconds apart)
    dup_1 = copy.deepcopy(base_txn)
    dup_1["transaction_id"] = "inj_dup_101"
    dup_1["amount"] = 850.00
    dup_1["name"] = "Electronics Superstore"
    dup_1["merchant_name"] = "Electronics Superstore"
    dup_1["personal_finance_category"] = {"primary": "general_merchandise", "detailed": "general_merchandise"}
    dup_1["datetime"] = "2026-08-16T14:00:00Z"

    dup_2 = copy.deepcopy(dup_1)
    dup_2["transaction_id"] = "inj_dup_102"
    dup_2["datetime"] = "2026-08-16T14:00:05Z"

    # Injection 2: Off-Hours Outlier (High Value Wire at 2:30 AM)
    off_hours = copy.deepcopy(base_txn)
    off_hours["transaction_id"] = "inj_night_201"
    off_hours["amount"] = 3500.00
    off_hours["name"] = "Wire Transfer Out"
    off_hours["merchant_name"] = "Wire Transfer Out"
    off_hours["category"] = ["Transfer", "Wire"]
    off_hours["personal_finance_category"] = {"primary": "transfer_out", "detailed": "wire_transfer"}
    off_hours["datetime"] = "2026-08-16T02:30:00Z"

    # Injection 3: Pure Spending Spike
    spike = copy.deepcopy(base_txn)
    spike["transaction_id"] = "inj_spike_301"
    spike["amount"] = 612.00
    spike["name"] = "Whole Foods Market"
    spike["merchant_name"] = "Whole Foods Market"
    spike["category"] = ["Food and Drink", "Groceries"]
    spike["personal_finance_category"] = {"primary": "food_and_drink", "detailed": "groceries"}
    spike["datetime"] = "2026-08-15T17:30:00Z"

    injected_list.extend([dup_1, dup_2, off_hours, spike])
    return injected_list

if __name__ == "__main__":
    if os.path.exists("access_token.txt"):
        with open("access_token.txt", "r") as f:
            token = f.read().strip()
        print("Reusing saved access token:", token)
    else:
        token = create_access_token()
        print("Created new access token:", token)
        with open("access_token.txt", "w") as f:
            f.write(token)

    transactions = sync_transactions(token)

    retries = 0
    while len(transactions) == 0 and retries < 5:
        print("No transactions yet, waiting 2 seconds and retrying...")
        time.sleep(2)
        transactions = sync_transactions(token)
        retries += 1

    print(f"\nPulled {len(transactions)} transactions")

    transactions_as_dicts = [txn.to_dict() for txn in transactions]

    # Inject custom synthetic anomalies into the dataset
    combined_transactions = inject_custom_anomalies(transactions_as_dicts)
    print(f"Injected synthetic anomalies. Total count now: {len(combined_transactions)}")

    with open("data/output/transactions_raw.json", "w") as f:
        json.dump(combined_transactions, f, indent=2, default=str)

    print("Saved to transactions_raw.json")

    # Save ground truth anomalies for evaluation purposes
    anomaly_ground_truth = [
        {
            "transaction_id": "inj_dup_101",
            "anomaly_type": "duplicate_charge",
            "reason": "Electronics Superstore $850.00 - first of two identical charges 5 seconds apart"
        },
        {
            "transaction_id": "inj_dup_102",
            "anomaly_type": "duplicate_charge",
            "reason": "Electronics Superstore $850.00 - second of two identical charges 5 seconds apart"
        },
        {
            "transaction_id": "inj_night_201",
            "anomaly_type": "off_hours_high_value",
            "reason": "Wire Transfer Out $3,500.00 at 2:30 AM - unusual hour, high value, wire category"
        },
        {
            "transaction_id": "inj_spike_301",
            "anomaly_type": "spending_spike",
            "reason": "Whole Foods Market $612.00 at an ordinary time - amount is far above typical grocery spend, no other unusual signal"
        }
    ]

    with open("data/ground_truth/ground_truth_anomalies.json", "w") as f:
        json.dump(anomaly_ground_truth, f, indent=2)

    print(f"Saved {len(anomaly_ground_truth)} ground-truth anomalies to ground_truth_anomalies.json")