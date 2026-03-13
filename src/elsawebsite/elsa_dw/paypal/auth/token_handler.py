import requests
from django.conf import settings
from tinydb import TinyDB, Query
from pathlib import PurePosixPath
import time
import logging

# Initialize TinyDB with a file to store tokens
db = TinyDB(
    PurePosixPath(settings.MAIN_DIR + "/elsa_dw/misc").joinpath("paypal_oauthtokens.json"),
    sort_keys=True,
    indent=4,
    separators=(',', ': ')
)
Token = Query()

def get_cached_paypal_access_token(account='SEA'):
    key = f'paypal_access_token_{account.lower()}'
    stored_token = db.get(Token.type == key)

    if stored_token and stored_token.get('expiration') > time.time():
        return stored_token['access_token']

    new_token = obtain_new_paypal_access_token(account)

    db.upsert({'type': key, 'access_token': new_token['access_token'], 'expiration': new_token['expiration']}, Token.type == key)
    return new_token['access_token']


def obtain_new_paypal_access_token(account='SEA'):
    paypal_api_url = f"{settings.PAYPAL_BASE_URL}/v1/oauth2/token"

    headers = {
        "Accept": "application/json",
        "Accept-Language": "en_US",
    }

    data = {
        "grant_type": "client_credentials",
    }

    if account.upper() == 'US':
        auth = (settings.PAYPAL_CLIENT_ID, settings.PAYPAL_SECRET_KEY)
    else:
        auth = (settings.SEA_PAYPAL_CLIENT_ID, settings.SEA_PAYPAL_SECRET_KEY)

    response = requests.post(paypal_api_url, headers=headers, data=data, auth=auth)

    if response.status_code == 200:
        access_token = response.json().get("access_token")
        expiration = time.time() + response.json().get("expires_in")
        return {'access_token': access_token, 'expiration': expiration}
    else:
        # Handle authentication failure
        logging.error(f"Authentication failed for account {account}. Error: {response.text}")
        return None
