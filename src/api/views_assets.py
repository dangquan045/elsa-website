from django.shortcuts import render
from django.views import View

from elsawebsite.utils.security import login_api, signup_api


class HMACJS(View):
    def get(self, request):
        return render(request, 'assets/hmacapi.js', {
            'login_url': login_api(),
            'signup_url': signup_api(),
        })