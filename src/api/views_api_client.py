import hashlib
import hmac
import json
import logging

from api.models_api_client import get_client
import requests
from django.http import HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from ratelimit.decorators import ratelimit

from elsawebsite import settings
from elsawebsite.utils.encrypt import api_client_key_decrypt
from elsawebsite.utils.throttling import real_ip
from logs.logger import ELSALog
from logs.message import build_message

logger = logging.getLogger(__name__)


def signature(message, secret):
    signed = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return signed


class Auth(View):
    """API to check if a request from an API client is valid.
        Method: POST
        Form-Data:
            client_id: string, the id assigned for the client
            user_id: string, the userId set by the client (it is not ELSA user)
            timestamp: string, current timestamp
            signature: A hash string created by hashing the json object of above 3 params.
                The code is used for hashing described below:
                ```
                    >>> import hashlib, hmac, json
                    >>> secret = "AtgoJHxyRPC2IaAXFsUpDoCg7bXttW430X3JIUbIRrU="
                    >>> message = json.dumps({
                    ...     "client_id": "Linguatec",
                    ...     "user_id": "hung001",
                    ...     "timestamp": "1712653752"
                    ... })
                    >>> print(hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest())
                    'a61431c75d105b6c46d85b4cb8a0985400f16ab9848c1fdd7f2a12ff05f24dce'
                ```
        Curl example:
            ```
                curl --location --request POST 'https://web-stag.elsanow.co/api/client/auth' \
                --form 'client_id="Linguatec"' \
                --form 'user_id="hung001"' \
                --form 'timestamp="1712653752"' \
                --form 'signature="a61431c75d105b6c46d85b4cb8a0985400f16ab9848c1fdd7f2a12ff05f24dce"'
            ```
    """
    captcha = False

    def response(self):
        return JsonResponse({'status': 'authenticated'})

    @method_decorator(ratelimit(key='ip', rate=settings.DEFAULT_LIMIT_RATE, method='POST', block=True))
    def post(self, request):
        try:
            if not self.check_captcha(request):
                json_resp = {
                    "success": False,
                    "error_code": "INVALID_CAPTCHA",
                    "msg": "Invalid captcha"
                }
                return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

            payload = request.POST.dict()
            client_id = payload.get('client_id')
            client = self.get_client(client_id)
            # authentication
            key = client.get('api_key')
            is_valid_client = self.authentication(payload, key)
            if not is_valid_client:
                json_resp = {
                    "success": False,
                    "error_code": "INVALID_CLIENT",
                    "msg": "Invalid client request"
                }
                return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
            # authorization
            total_licences = client.get('data', {}).get('licences')
            used_licences = client.get('data', {}).get('used_licences')
            user_id = payload.get('user_id')
            is_new_user = self.is_new_user(user_id, client_id)
            if is_new_user:
                if used_licences >= total_licences:
                    json_resp = {
                        "success": False,
                        "error_code": "OUT_OF_SLOT",
                        "msg": "No available slot"
                    }
                    return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
                # update_use_licences
            else:
                is_active_user = self.is_active_user(user_id, client_id)
                if is_active_user:
                    json_resp = {
                        "success": False,
                        "error_code": "LIMITED_ACTIVE_SESSION",
                        "msg": "Your account is being used"
                    }
                    return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

            return self.response()
        except:
            msg = build_message(function_name='api_client_post',
                                step_purpose='Authentication')
            ELSALog().critical(msg)
            json_resp = {
                "success": False,
                "error_code": "SERVER_ERROR",
                "msg": "server error"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=500)

    def is_new_user(self, user_id, client_id):
        return True

    def is_active_user(self, user_id, client_id):
        return True

    def get_client(self, client_id):
        return get_client(client_id)

    def authentication(self, payload, token):
        # signature == HASH(client id, timestamp, user id)
        tmp = {k: payload[k] for k in payload if k != 'signature'}
        secret = api_client_key_decrypt(token)
        checked_signature = signature(json.dumps(tmp), secret)
        if checked_signature != payload.get('signature'):
            return False
        return True

    def check_captcha(self, request):
        if self.captcha:
            user_ip = real_ip(request)
            captcha_url = settings.CAPTCHA_URL
            secret_key = settings.GOOGLE_RECAPTCHA_INVISIBLE_SECRET_KEY
            if request.POST.get('g-recaptcha-version') == '3':
                secret_key = settings.GOOGLE_RECAPTCHA_V3_SECRET_KEY
            values = {
                'secret': secret_key,
                'response': request.POST.get(u'g-recaptcha-response', None),
                'remoteip': user_ip,
            }
            captcha_response = requests.post(captcha_url, params=values)
            result = json.loads(captcha_response.text)
            if not result['success']:
                return False
            if request.POST.get('g-recaptcha-version') == '3':
                # https://developers.google.com/recaptcha/docs/v3#site_verify_response
                score = result['score']
                if score < 0.4:
                    return False
        return True


class Authorization(Auth):
    def response(self):
        return JsonResponse({'session_token': 'session_token'})
