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