import json
import logging
import time as tm
import traceback
from datetime import datetime, timedelta

import requests
from django.conf import settings
from django.contrib.sessions.models import Session
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.utils.cache import get_cache_key
from django.views import View
from elsawebsite.utils import email, s3
from elsawebsite.utils.s3 import get_cache_json, del_cache_key

logger = logging.getLogger(__name__)


class GetRedisValue(View):
    def get(self, request):
        try:
            keyjson = request.GET.get('keyjson')
            if keyjson:
                return JsonResponse(get_cache_json(keyjson))
            key = request.GET.get('key')
            if key:
                return JsonResponse({key: get_cache_key(key)})
        except Exception as e:
            return HttpResponse(json.dumps({
                'error': f"{str(e)}",
            }), content_type='application/json', status=500)

        return HttpResponse(json.dumps({
            'result': 'not found',
        }), content_type='application/json', status=400)


class DelRedisValue(View):
    def get(self, request):
        try:
            key = request.GET.get('key')
            if key:
                del_cache_key(key)
                return JsonResponse({'result': 'finish'})
        except Exception as e:
            return HttpResponse(json.dumps({
                'error': f"{str(e)}",
            }), content_type='application/json', status=500)

        return HttpResponse(json.dumps({
            'result': 'not found',
        }), content_type='application/json', status=400)
