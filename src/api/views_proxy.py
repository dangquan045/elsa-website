import base64
import hashlib
import hmac
import json
import logging
import time
import uuid
from configuration.data import configuration
import sentry_sdk

import jwt
import requests
from django.http import HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from ratelimit.decorators import ratelimit

from elsawebsite import settings
from elsawebsite.utils.s3 import get_cache_string, set_cache_string, get_ttl, increase_1
from elsawebsite.utils.throttling import real_ip

logger = logging.getLogger(__name__)


def signature(message, secret):
    signed = hmac.new(secret, message.encode(), hashlib.sha256).hexdigest()
    return signed


class SpeechAPI(View):
    captcha = True

    @method_decorator(ratelimit(key='ip', rate=settings.DEFAULT_LIMIT_RATE, method='POST', block=True))
    def post(self, request):
        captcha = request.POST.get('g-recaptcha-setting', 'True')
        self.captcha = not captcha == 'False'
        if "sentence" not in request.POST:
            return JsonResponse({"error": "sentence is required"})
        if "packet_file" not in request.POST and "packet_file" not in request.FILES:
            # packet_file is file or encoded string of binary content
            return JsonResponse({"error": "packet_file is required"})
        if not self.check_captcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
                "msg": "Invalid captcha"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

        payload = json.loads(json.dumps(request.POST))
        payload["ts"] = str(int(time.time()))

        if "packet_file" in request.FILES:
            base64_bytes = base64.b64encode(request.FILES.get('packet_file').read())
            payload["packet_file"] = base64_bytes.decode('ascii')

        secret_str = signature(settings.SPEECH_ACCESS, settings.SPEECH_SECRET_KEY.encode())
        signed = signature(json.dumps(payload, separators=(",", ":")), secret_str.encode())

        headers = {
            "Elsa-Signature": signed,
            "Elsa-Access": settings.SPEECH_ACCESS,
        }

        try:
            response = requests.post(settings.SPEECH_SCORE_AUDIO_URL, headers=headers, data=payload)
            score = response.json()
        except:
            score = {}

        return JsonResponse(score)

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


class ELSAAIAPI(SpeechAPI):
    cache_time = 24*60*60
    minute = 60
    hour = 60 * minute
    day = 24 * hour
    week = 7 * day
    number_of_game_per_ip_per_hour = 20
    number_of_game_per_ip_per_min = 3
    total_game_per_min = 100
    total_game_per_hour = 1000
    total_game_per_day = 10000
    total_game_per_week = 30000
    httponly = True
    samesite = "strict"  #'samesite must be "lax" or "strict".'
    secure = True
    domain = settings.SESSION_COOKIE_DOMAIN
    captcha = False

    def get_limit(self):
        config = configuration().get('release', {})
        limit = config.get('elsa_ai_game_limit', {})
        return {
            'open_elsa_ai_api': config.get('open_elsa_ai_api'),
            'no_game_per_day': limit.get('number_of_game_per_day', 1),
            'no_game_per_ip_per_hour': limit.get('number_of_game_per_ip_per_hour', 0),
            'no_game_per_ip_per_min': limit.get('number_of_game_per_ip_per_min', 0),
            'total_game_per_week': limit.get('total_game_per_week', 0),
            'total_game_per_day': limit.get('total_game_per_day', 0),
            'total_game_per_hour': limit.get('total_game_per_day', 0),
            'total_game_per_min': limit.get('total_game_per_day', 0),
            'captcha': limit.get('captcha', self.captcha),
            'captcha_checkin': limit.get('captcha_checkin', self.captcha),
        }

    # @sentry_sdk.trace
    def get_token(self, device_id=None):
        url = settings.PRODUCTION_URL + "/api/v1/i/account/elsa-ai-experience"

        if settings.ELSA_STAGE in ('development', 'staging'):
            url = settings.STAGING_URL + "/api/v1/i/account/elsa-ai-experience"

        body = {
            "device_id": device_id or str(uuid.uuid4()).replace('-', '')[:10],
            "ts": int(time.time()) + 60
        }
        signature = hmac.new(settings.VOUCHER_SECRET_KEY.encode(),
                             json.dumps(body).encode(), hashlib.sha256).hexdigest()

        headers = {
            'Content-Type': 'application/json',
            'Accept-Charset': 'UTF-8',
            'Elsa-Access': settings.VOUCHER_ELSA_ACCESS,
            'Elsa-Signature': signature
        }

        try:
            response = requests.post(url, headers=headers, json=body)
            res = response.json()
        except:
            res = {}
        return res

    # @sentry_sdk.trace
    def check_redis(self, device_id, user_ip, limit):
        # device_id = get_cache_string(f'{device_id}_elsa_ai_limitation')
        # user_ip_count = int(get_cache_string(f'{user_ip}_elsa_ai_limitation') or 0)
        # if device_id:
        #     return False
        # if user_ip_count > self.number_of_game_per_ip_per_hour:
        #     return False

        if not self.check_limit_count(f'{device_id}_no_game_per_day', limit.get('no_game_per_day', 1)):
            return False
        if limit.get('no_game_per_ip_per_hour'):
            if not self.check_limit_count(f'{user_ip}_no_game_per_ip_per_hour', limit.get('no_game_per_ip_per_hour')):
                return False
        if limit.get('no_game_per_ip_per_min'):
            if not self.check_limit_count(f'{user_ip}_no_game_per_ip_per_min', limit.get('no_game_per_ip_per_min')):
                return False
        if limit.get('total_game_per_min'):
            if not self.check_limit_count(f'total_game_per_min', limit.get('total_game_per_min')):
                return False
        if limit.get('total_game_per_hour'):
            if not self.check_limit_count(f'total_game_per_hour', limit.get('total_game_per_hour')):
                return False
        if limit.get('total_game_per_day'):
            if not self.check_limit_count(f'total_game_per_day', limit.get('total_game_per_day')):
                return False
        if limit.get('total_game_per_week'):
            if not self.check_limit_count(f'total_game_per_week', limit.get('total_game_per_week')):
                return False
        return True

    def check_limit_count(self, key, limit):
        try:
            _count = int(get_cache_string(key) or 0)
            if _count > limit:
                return False
            return True
        except:
            logger.exception(f'update_limit_count {key}')

    # @sentry_sdk.trace
    def set_redis(self, device_id, user_ip, limit):
        # set_cache_string(f'{device_id}_elsa_ai_limitation', 1, ttl=self.day)
        # user_ip_count = get_cache_string(f'{user_ip}_elsa_ai_limitation')
        # ip_cache_time = self.hour
        # if user_ip_count:
        #     user_ip_count = int(user_ip_count) + 1
        #     ttl = get_ttl(f'{user_ip}_elsa_ai_limitation')
        #     if ttl > 0:
        #         ip_cache_time = ttl
        # else:
        #     user_ip_count = 1
        # set_cache_string(f'{user_ip}_elsa_ai_limitation', user_ip_count, ttl=ip_cache_time)

        try:
            self.update_limit_count(f'{device_id}_no_game_per_day', self.day)
            if limit.get('no_game_per_ip_per_hour'):
                self.update_limit_count(f'{user_ip}_no_game_per_ip_per_hour', self.hour)
            if limit.get('no_game_per_ip_per_min'):
                self.update_limit_count(f'{user_ip}_no_game_per_ip_per_min', self.minute)
            if limit.get('total_game_per_min'):
                self.update_limit_count('total_game_per_min', self.minute)
            if limit.get('total_game_per_hour'):
                self.update_limit_count('total_game_per_hour', self.hour)
            if limit.get('total_game_per_day'):
                self.update_limit_count('total_game_per_day', self.day)
            if limit.get('total_game_per_week'):
                self.update_limit_count('total_game_per_week', self.week)
        except:
            logger.exception('set redis')

    def update_limit_count(self, key, ttl):
        try:
            _count = get_cache_string(key)
            if _count:
                increase_1(key)
            else:
                set_cache_string(key, 1, ttl=ttl)
            # _count = get_cache_string(key)
            # cache_time = ttl
            # if _count:
            #     _count = int(_count) + 1
            #     _cache_time = get_ttl(key)
            #     if _cache_time > 0:
            #         cache_time = _cache_time
            # else:
            #     _count = 1
            # set_cache_string(key, _count, ttl=cache_time)
        except:
            logger.exception(f'update_limit_count {key}')

    # @sentry_sdk.trace
    def limit_number_of_game(self, request, limit, max_game_per_day=1):
        # device_id = request.POST.get('device_id')
        check_in = request.POST.get('token')
        ts = request.COOKIES.get('device_checkin_ai')
        user_ip = real_ip(request)
        cookie_device_id = request.COOKIES.get('device_id_ai', '')
        try:
            cookie_device_number = int(request.COOKIES.get('device_number_ai', 0))
        except:
            cookie_device_number = 0
        cookie_device_session = request.COOKIES.get('device_session_ai', '')
        # check
        if cookie_device_number >= limit.get('no_game_per_day', max_game_per_day):
            return {
                'status': False,
                'reason': 'limit!'
            }
        if not cookie_device_session or not cookie_device_id:
            return {
                'status': False,
                'reason': 'unfollow'
            }
        if self.sign(f'{cookie_device_id}_{ts}') != check_in:
            return {
                'status': False,
                'reason': 'suspicious!'
            }
        if int(time.time()) - int(ts) > 300:
            return {
                'status': False,
                'reason': 'expired'
            }
        if int(time.time()) - int(ts) < 0.5:
            return {
                'status': False,
                'reason': 'too quick'
            }
        try:
            # check checkin session
            assert self.sign(f'{user_ip}_{cookie_device_id}_{ts}') == cookie_device_session
        except:
            return {
                'status': False,
                'reason': 'suspicious'
            }
        if not self.check_redis(cookie_device_id, user_ip, limit):
            return {
                'status': False,
                'reason': 'limit'
            }

        return {
                'status': True,
                'value': cookie_device_id
            }


    @staticmethod
    def sign(raw_sign):
        secret_key = settings.SECRET_KEY
        h = hmac.new(secret_key.encode(), raw_sign.encode(), hashlib.sha256)
        signature = h.hexdigest()
        return signature

    def create_cookie_session_token(self, device_id, user_ip, number):
        # header_data = {
        #     "alg": "HS256",
        #     "typ": "JWT"
        # }

        payload_data = {
            'device_id': device_id,
            'user_ip': user_ip,
            'session': self.sign(f'{device_id}__{number}'),
            'number': number
        }
        # return jwt.encode(payload_data, settings.SECRET_KEY, algorithm="HS256", headers=header_data)
        return payload_data['session']

    def set_cookie(self, request, response, limit):
        if json.loads(response.getvalue().decode())['success']:
            user_ip = real_ip(request)
            device_id = request.COOKIES.get('device_id_ai', '') or request.POST.get('device_id')
            try:
                cookie_device_number = int(request.COOKIES.get('device_number_ai', 0))
            except:
                cookie_device_number = 0
            cookie_device_number += 1

            response.set_cookie('device_number_ai', cookie_device_number, max_age=self.cache_time,
                                domain=self.domain, httponly=self.httponly, secure=self.secure, samesite=self.samesite)
            response.set_cookie('device_id_ai', device_id, max_age=self.cache_time,
                                domain=self.domain, httponly=self.httponly, secure=self.secure, samesite=self.samesite)
            # session = self.create_cookie_session_token(device_id, user_ip, cookie_device_number)
            # response.set_cookie('device_session_ai', session, max_age=self.cache_time,
            #                     domain=self.domain, httponly=self.httponly, secure=self.secure, samesite=self.samesite)
            self.set_redis(device_id, user_ip, limit)
        return response

    # @sentry_sdk.trace
    def process(self, request, limit):
        # if "device_id" not in request.POST:
        #     json_resp = {
        #         "success": False,
        #         "error_code": "MISSING_DEVICE_INFO",
        #         "msg": "Missing device_id"
        #     }
        #     return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

        if limit.get('captcha') and not self.check_captcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
                "msg": "Invalid captcha"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
        device_id = self.limit_number_of_game(request, limit)
        if not device_id['status']:
            json_resp = {
                "success": False,
                "error_code": "GAME_LIMITED",
                "msg": "The number of games has reached the limitation",
                "reason": device_id['reason']
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
        res = self.get_token(device_id=device_id['value'])
        x = res.get('session')
        if x:
            # try:
            #     mess = f'ELSA AI SUCCESS: User IP: {real_ip(request)}'
            #     # mess = 'ELSA AI SUCCESS CASE'
            #     sentry_sdk.capture_message(mess)
            # except:
            #     pass
            try:
                return JsonResponse({
                    "success": True,
                    'xt': x[: 10], 'ok': x[10:20], 'en': x[20:],
                    'ko': base64.b64encode(x[10:20].encode()).decode()
                })
            except Exception as e:
                sentry_sdk.capture_exception(e)
                logger.exception('ELSAAIAPI')
        return JsonResponse({
            "success": False,
            "error_code": "UNHANDLED",
            "msg": json.dumps(res)
        })

    # @sentry_sdk.trace
    @method_decorator(ratelimit(key='ip', rate=settings.DEFAULT_LIMIT_RATE, method='POST', block=True))
    def post(self, request):
        limit = self.get_limit()
        if not limit.get('open_elsa_ai_api'):
            return JsonResponse({
                "success": False,
                "error_code": "STOP",
                "msg": "Service is under maintenance"
            })
        with sentry_sdk.start_transaction(op="task", name="ELSA AI"):
            response = self.process(request, limit)
            self.set_cookie(request, response, limit)
            return response


class ELSAAIAPICHECKIN(ELSAAIAPI):
    captcha = False

    @method_decorator(ratelimit(key='ip', rate=settings.DEFAULT_LIMIT_RATE, method='POST', block=True))
    def post(self, request):
        limit = self.get_limit()
        if not limit.get('open_elsa_ai_api'):
            return JsonResponse({
                "success": False,
                'status': 'stop',
                "error_code": "STOP",
                "msg": "Service is under maintenance"
            })
        if limit.get('captcha_checkin') and not self.check_captcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
                "msg": "Invalid captcha",
                "status": "Invalid captcha"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
        ts = int(time.time())
        max_age = 300  # 5 mins
        user_ip = real_ip(request)
        device_id = request.POST.get('device_id')
        token = self.sign(f'{device_id}_{ts}')

        response = JsonResponse({
            'success': False,
            'status': 'Missing param'
        })
        if device_id:
            response = JsonResponse({
                'success': True,
                'status': 'limited',
                'token': token
            })
            session = self.sign(f'{user_ip}_{device_id}_{ts}')
            response.set_cookie('device_session_ai', session, max_age=max_age,
                                domain=self.domain, httponly=self.httponly, secure=self.secure, samesite=self.samesite)
            response.set_cookie('device_checkin_ai', ts, max_age=max_age,
                                domain=self.domain, httponly=self.httponly, secure=self.secure, samesite=self.samesite)
            response.set_cookie('device_id_ai', device_id, max_age=max_age,
                                domain=self.domain, httponly=self.httponly, secure=self.secure, samesite=self.samesite)
        return response
