import os
import json
import plaid
from plaid.api import plaid_api
from plaid.model.sandbox_public_token_create_request import SandboxPublicTokenCreateRequest
from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
from plaid.model.products import Products
from plaid.model.investments_holdings_get_request import InvestmentsHoldingsGetRequest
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


def create_investments_access_token():
    """
    Creates a sandbox Item using Plaid's standard test user requesting the Investments product specifically.
    """
    public_token_request = SandboxPublicTokenCreateRequest(
        institution_id="ins_109508",
        initial_products=[Products("investments")],
        options={
            "override_username": "user_good",
            "override_password": "pass_good"
        }
    )
    public_token_response = client.sandbox_public_token_create(public_token_request)
    public_token = public_token_response["public_token"]

    exchange_request = ItemPublicTokenExchangeRequest(public_token=public_token)
    exchange_response = client.item_public_token_exchange(exchange_request)

    return exchange_response["access_token"]

def get_holdings(access_token):
    """
    Fetches holdings and securities data including each holding's
    tax_lots array (cost basis, purchase price, purchase date per lot).
    """
    request = InvestmentsHoldingsGetRequest(access_token=access_token)
    response = client.investments_holdings_get(request)
    return response

if __name__ == "__main__":
    if os.path.exists("investments_access_token.txt"):
        with open("investments_access_token.txt", "r") as f:
            token = f.read().strip()
        print("Reusing saved investments access token:", token)
    else:
        token = create_investments_access_token()
        print("Created new investments access token:", token)
        with open("investments_access_token.txt", "w") as f:
            f.write(token)

    response = get_holdings(token)

    print(f"\nAccounts: {len(response['accounts'])}")
    print(f"Holdings: {len(response['holdings'])}")
    print(f"Securities: {len(response['securities'])}")