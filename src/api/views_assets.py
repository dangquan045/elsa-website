from django.shortcuts import render
from django.views import View

from elsawebsite import settings
from elsawebsite.utils.security import login_api, signup_api, cf_hmac_sign, cf_hmac_sign_token


class HMACJS(View):
    def get(self, request):
        return render(request, 'assets/hmacapi.js', {
            'login_token': cf_hmac_sign_token(settings.ELSA_LOGIN_URL_V2),
            'signup_token': cf_hmac_sign_token(settings.ELSA_SIGNUP_URL_V2),
            'login_url': settings.ELSA_LOGIN_URL_V2,
            'signup_url': settings.ELSA_SIGNUP_URL_V2,
            'domain': settings.ELSA_BE_HOST
        })


class HMACJSV2(View):
    def get(self, request):
        return render(request, 'assets/hmacapiv2.js', {
            'login_token': cf_hmac_sign_token(settings.ELSA_LOGIN_URL_V2),
            'signup_token': cf_hmac_sign_token(settings.ELSA_SIGNUP_URL_V2),
            'login_url': settings.ELSA_LOGIN_URL_V2,
            'signup_url': settings.ELSA_SIGNUP_URL_V2,
            'domain': settings.ELSA_BE_HOST
        })

class HMACJSCreator(View):
    def get(self, request):
        return render(request, 'assets/hmaccreatorapi.js', {
            'reg_tok': cf_hmac_sign_token(settings.ELSA_CREATOR_REGISTOR_URL),
            'register_url': settings.ELSA_CREATOR_REGISTOR_URL,
            'domain': settings.ELSA_BE_HOST
        })
