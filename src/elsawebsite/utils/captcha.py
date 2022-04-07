import json

import requests
from django.conf import settings
from django.http import HttpResponse

from elsawebsite.utils import s3
from elsawebsite.utils.throttling import real_ip
from helper import profile as pf


def captcha_validator(view, request):
    def _captcha_validate():
        token = ''
        version = ''
        if request.method == 'GET':
            if not getattr(view, 'protect_get', False):
                return True
            token = request.GET.get(u'g-recaptcha-response', None)
            version = request.GET.get('g-recaptcha-version')
        if request.method == 'POST':
            token = request.POST.get(u'g-recaptcha-response', None)
            version = request.POST.get('g-recaptcha-version')
        if s3.IS_CAPTCHA['captcha']:
            user_ip = real_ip(request)
            secret_key = settings.GOOGLE_RECAPTCHA_SECRET_KEY
            if version == '2':
                secret_key = settings.GOOGLE_RECAPTCHA_INVISIBLE_SECRET_KEY
            if version == '3':
                secret_key = settings.GOOGLE_RECAPTCHA_V3_SECRET_KEY
            # if version == 'enterprise':
            #  TODOhttps://cloud.google.com/recaptcha-enterprise/docs/create-assessment#creating_an_assessment_using_the_rest_api_or_client_libraries
            values = {
                'secret': secret_key,
                'response': token,
                'remoteip': user_ip,
            }
            captcha_response = requests.post(settings.CAPTCHA_URL, params=values)
            result = json.loads(captcha_response.text)
            if version == '3':
                # https://developers.google.com/recaptcha/docs/v3#site_verify_response
                score = result['score']
                if score < 0.8:
                    return False
            return result['success']
        return True
    if not _captcha_validate():
        fail_case_handler = getattr(view, 'captcha_invalid_response', False)
        if not fail_case_handler:
            return HttpResponse('Invalidated', status=400)
        else:
            return fail_case_handler(request)


def captcha_decorator(fail_case_response=None):
    return pf.create_validation_decorator_for_class(
        captcha_validator,
        fail_case_response
    )