import hashlib
import hmac
import json
import time

import requests
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def call_be_api(api_path, json_body={}, json_params={}, method='post'):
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
    text = ''
    try:
        # response = requests.post(url, headers=headers, json=json_body)
        response = requests.request(method, url, headers=headers, json=json_body, params=json_params)
        text = response.text
        res = response.json()
    except:
        logger.exception(f'call_be_api: {url} {text}')
        res = {}
    return res


def call_ai_tutor_api(api_path, session_token, json_params={}, json_body={}, method='get'):
    url = settings.AI_TUTOR_SERVER_URL + api_path
    headers = {"session_token": f"ELSA {session_token}"}
    text = ''
    try:
        response = requests.request(method, url, headers=headers, json=json_body, params=json_params)
        text = response.text
        res = response.json()
    except:
        logger.exception(f'call_be_api: {url} {text}')
        res = {}
    return res
