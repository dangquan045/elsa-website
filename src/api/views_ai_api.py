from urllib import parse
from django.http import HttpResponse
from django.shortcuts import render
from datetime import timedelta, datetime, time

from django.template import Template, RequestContext
from django.utils import timezone
from django.conf import settings
from django.views import View
from django.template.loader import get_template

import json
import logging
import requests
logger = logging.getLogger(__name__)


class SilentListener(View):
    def get(self, request, job_id):
        if job_id:
            res = requests.get(f'http://silent-listener.silent-listener/query/{job_id}')
            return HttpResponse(json.dumps(res.json()), status=200, content_type='application/json',)
        else:
            return HttpResponse('Not Found!', status=400)

    def post(self, request):
        print(f'SilentListener {request.POST.dict()}')
        res = requests.post('http://silent-listener.silent-listener/submit', files=request.FILES.dict(),
                            json=request.POST.dict())
        return HttpResponse(json.dumps(res.json()), status=200, content_type='application/json',)


class ExternalApiToken(View):
    def get(self, request):
        # TODO: using cache
        t = request.GET.get('expiration', '1d')
        token_id = request.GET.get('token_id', '1234')
        external_user_id = request.GET.get('external_user_id', 'vietcetera')
        API_KEY = 'Bc4EWsyAxW5Y0eF0imva60kLs/sqikx27/2AIywn99k+BqCKCFZhCCt4Q3rZ1NAp8DiUWBxB6GUnSMV+MDns4Q=='
        res = requests.post(f'https://api.elsanow.io/clients-gateway/token/create',
                            data={'token_id': token_id, 'expiration': t, 'external_user_id': external_user_id},
                            headers={'Authorization': f'ELSA {API_KEY}'})
        if res:
            return HttpResponse(json.dumps(res.json()), status=200, content_type='application/json', )
        else:
            return HttpResponse('Not Found!', status=400)