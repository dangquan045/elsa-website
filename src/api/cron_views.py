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
        _ = Session.objects.filter(expire_date__lt=timezone.now()).delete()
        logger.info(f'Finish cronjob: clearsessions {_}')
        return HttpResponse(json.dumps(_), content_type='application/json', status=200)
