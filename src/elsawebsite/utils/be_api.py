import hashlib
import hmac
import json
import time

import requests
from django.conf import settings


def call_be_api(api_path, json_body, method='post'):
    url = settings.PRODUCTION_URL + api_path

    if settings.ELSA_STAGE in ('development', 'staging'):
        url = settings.STAGING_URL + api_path
    if not json_body.get('ts'):
        json_body["ts"] = int(time.time())
    signature = hmac.new(settings.VOUCHER_SECRET_KEY.encode(),
                         json.dumps(json_body).encode(), hashlib.sha256).hexdigest()

    headers = {
        'Content-Type': 'application/json',
        'Accept-Charset': 'UTF-8',
        'Elsa-Access': settings.VOUCHER_ELSA_ACCESS,
        'Elsa-Signature': signature
    }

    try:
        # response = requests.post(url, headers=headers, json=json_body)
        response = requests.request(method, url, headers=headers, json=json_body)
        res = response.json()
    except:
        res = {}
    return res
