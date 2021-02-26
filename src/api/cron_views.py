import json
import logging
from django.utils import timezone

from django.contrib.sessions.models import Session
from django.http import HttpResponse
from django.views import View
logger = logging.getLogger(__name__)


class CleanCron(View):
    def get(self, request):
        logger.info('Start cronjob: clearsessions')
        Session.objects.filter(expire_date__lt=timezone.now()).delete()
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)
