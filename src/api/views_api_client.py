import hashlib
import hmac
import json
import logging
import time
import uuid

from api.models_api_client import get_client, add_new_user_licenses, APIClientUser, scenarios
import requests
from django.http import HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View

from elsawebsite.utils.be_api import call_be_api
from elsawebsite.utils.s3 import get_cache_string, increase_1, set_cache_string
from ratelimit.decorators import ratelimit

from elsawebsite import settings
from elsawebsite.utils.encrypt import api_client_key_decrypt
from elsawebsite.utils.throttling import real_ip
from logs.context import create_log_context_decorator_for_class
from logs.logger import ELSALog
from logs.message import build_message

logger = logging.getLogger(__name__)
CACHED_CLIENTS = {}


def signature(message, secret):
    signed = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return signed


@create_log_context_decorator_for_class(scope='api_client', logger=__name__, slack_channel='server')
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
    authen = True
    author = False
    redis_ttl = 25
    concurrent_playing = 1

    def get_token(self, device_id=None):
        # TODO: dynamic API endpoint for each client
        url_path = "/api/v1/i/account/linguatec-elsa-ai-experience"
        body = {
            "device_id": device_id or str(uuid.uuid4()).replace('-', '')[:10],
            "ts": int(time.time()) + 60
        }
        return call_be_api(url_path, body, method='post').get('session')

    def response(self, **kwargs):
        return JsonResponse({"success": True, 'status': 'authenticated'})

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
            user_id = payload.get('user_id')
            client = None
            if self.authen:
                client = self.get_cache_client(client_id)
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
            if self.author:
                if client is None or client.get('cache'):
                    client = self.get_client(client_id)
                # authorization
                total_licences = client.get('licences', 0)
                used_licences = client.get('used_licences', 0)
                user = self.get_user(client_id, user_id)
                is_new_user = user is None
                if is_new_user:
                    if used_licences >= total_licences:
                        json_resp = {
                            "success": False,
                            "error_code": "OUT_OF_SLOT",
                            "msg": "Unavailable"
                        }
                        return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
                    # update_use_licences
                    add_new_user_licenses(client_id, user_id)
                else:
                    is_active_user = user.get('active')
                    if not is_active_user:
                        json_resp = {
                            "success": False,
                            "error_code": "INACTIVE_USER",
                            "msg": "Your account has been deactivated"
                        }
                        return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
                    # is_playing_user = user.get('playing') > 0
                    is_playing_user = self.check_redis(client_id, user_id)
                    if is_playing_user:
                        json_resp = {
                            "success": False,
                            "error_code": "LIMITED_ACTIVE_SESSION",
                            "msg": "You can not play on two devices at the same time"
                        }
                        return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
                    else:
                        self.set_redis(client_id, user_id)
            return self.response(client_id=client_id, user_id=user_id)
        except:
            msg = build_message(function_name='api_client_post', step_purpose='Authentication')
            ELSALog().critical(msg)
            json_resp = {
                "success": False,
                "error_code": "SERVER_ERROR",
                "msg": "server error"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=500)

    def get_user(self, client_id, user_id):
        return APIClientUser.get_client_user(client_id, user_id)
    

    def set_user_playing(self, client_id, user_id):
        APIClientUser.count_playing(client_id, user_id)

    def get_client(self, client_id):
        """ Save database client to memory to quick access later
        """
        tmp = get_client(client_id)
        if tmp:
            CACHED_CLIENTS[client_id] = tmp
            # Mark the data as cached data, not refresh data
            CACHED_CLIENTS[client_id]['cache'] = True
        return tmp

    def get_cache_client(self, client_id):
        global CACHED_CLIENTS
        if client_id in CACHED_CLIENTS:
            return CACHED_CLIENTS[client_id]
        else:
            return get_client(client_id)

    def authentication(self, payload, token):
        # signature == HASH(client id, timestamp, user id)
        tmp = {k: payload[k] for k in payload if k != 'signature'}
        secret = api_client_key_decrypt(token)
        checked_signature = signature(json.dumps(tmp), secret)
        if checked_signature != payload.get('signature'):
            return False
        return True

    def _redis_key(self, client_id, user_id):
        return f'{client_id}_$_{user_id}'
    
    def check_redis(self, client_id, user_id):
        return self.check_limit_count(self._redis_key(client_id, user_id), self.concurrent_playing)
        
    def check_limit_count(self, key, limit):
        try:
            _count = int(get_cache_string(key) or 0)
            print(key, _count, limit)
            if _count >= limit:
                return True
            return False
        except:
            msg = build_message(function_name='check_limit_count', step_purpose='Authorization')
            ELSALog().critical(msg)
            return False

    def set_redis(self, client_id, user_id):
        self.update_limit_count(self._redis_key(client_id, user_id), self.redis_ttl)

    def update_limit_count(self, key, ttl):
        try:
            _count = get_cache_string(key)
            if _count:
                increase_1(key)
            else:
                print('go', key)
                set_cache_string(key, 1, ttl=ttl)
                print('go', get_cache_string(key))
        except:
            msg = build_message(function_name='update_limit_count', step_purpose='Authorization')
            ELSALog().critical(msg)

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
    authen = True
    author = True

    def response(self, **kwargs):
        # TODO: get device_id from request and pass it to get_token function
        return JsonResponse({"success": True, 'session_token': self.get_token()})


class Heartbeat(Auth):
    authen = True
    author = False

    def response(self, **kwargs):
        self.set_redis(kwargs.get('client_id'), kwargs.get('user_id'))
        return JsonResponse({"success": True, 'status': 'checked'})


class Scenarios(Auth):
    def get(self, request):
        # TODO: dynamic scenarios list for each client
        return JsonResponse({"success": True, **scenarios})
