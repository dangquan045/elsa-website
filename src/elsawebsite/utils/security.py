import hmac
import base64
import urllib.parse
import time
from hashlib import sha256

from django.conf import settings

from logs.logger import ELSALog
from logs.message import build_message


def cf_hmac_sign_token(api_endpoint, secret=settings.CF_HMAC_SECRET):
    try:
        # api_endpoint = "/user/api/v2/account/login" # if we use http.request.uri in Cloudflare expression
        separator = "?verify="
        timestamp = str(int(time.time()))

        digest = hmac.new(secret.encode('utf8'), "{}{}".format(api_endpoint, timestamp).encode('utf8'), sha256)
        token = urllib.parse.quote_plus(base64.b64encode(digest.digest()))

        return "{}-{}".format(timestamp, token)
    except Exception as e:
        msg = build_message(function_name='cf_hmac_sign', step_purpose='return full path')
        ELSALog().critical(msg, extra={
            'is_empty_secret': not secret,
            'is_empty_endpoint': not api_endpoint
        }, exp=e)
        return ''


def cf_hmac_sign(api_endpoint, secret=settings.CF_HMAC_SECRET):
    try:
        # api_endpoint = "/user/api/v2/account/login" # if we use http.request.uri in Cloudflare expression
        separator = "?verify="
        timestamp = str(int(time.time()))

        digest = hmac.new(secret.encode('utf8'), "{}{}".format(api_endpoint, timestamp).encode('utf8'), sha256)
        token = urllib.parse.quote_plus(base64.b64encode(digest.digest()))

        return "{}{}{}-{}".format(api_endpoint, separator, timestamp, token)
    except Exception as e:
        msg = build_message(function_name='cf_hmac_sign', step_purpose='return full path')
        ELSALog().critical(msg, extra={
            'is_empty_secret': not secret,
            'is_empty_endpoint': not api_endpoint
        }, exp=e)
        return api_endpoint


def login_api():
    return settings.ELSA_BE_HOST + cf_hmac_sign(settings.ELSA_LOGIN_URL_V2)


def signup_api():
    return settings.ELSA_BE_HOST + cf_hmac_sign(settings.ELSA_SIGNUP_URL_V2)


# curl --location --request \
# POST 'https://pool.elsanow.io/user/api/v2/account/login?verify=1624961134-NGC56%2BwJP' \
# --data-raw '{
#     "email": "",
#     "password": ""
# }'
