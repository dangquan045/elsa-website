import base64
import hashlib
import hmac
import json
import logging
import time
import uuid

import requests
from django.http import HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from ratelimit.decorators import ratelimit

from elsawebsite import settings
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

    @method_decorator(ratelimit(key='ip', rate=settings.DEFAULT_LIMIT_RATE, method='POST', block=True))
    def post(self, request):
        captcha = request.POST.get('g-recaptcha-setting', 'True')
        self.captcha = not captcha == 'False'
        if "device_id" not in request.POST:
            json_resp = {
                "success": False,
                "error_code": "MISSING_DEVICE_INFO",
                "msg": "Missing device_id"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

        if not self.check_captcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
                "msg": "Invalid captcha"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

        res = self.get_token(device_id=request.POST.get('device_id'))
        x = res.get('session')
        if x:
            try:
                return JsonResponse({
                    "success": True,
                    'xt': x[: 10], 'ok': base64.b64encode(x[10:20].encode()).decode(), 'en': x[20:]
                })
            except:
                logger.exception('ELSAAIAPI')
        return JsonResponse({
            "success": False,
            "error_code": "UNHANDLED",
            "msg": json.dumps(res)
        })