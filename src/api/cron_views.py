import json
import logging

from django.core import management
from django.http import HttpResponse
from django.views import View
logger = logging.getLogger(__name__)


class CleanCron(View):
    def get(self, request):
        logger.info('Start cronjob: clearsessions')
        management.call_command("clearsessions", verbosity=0)
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)
