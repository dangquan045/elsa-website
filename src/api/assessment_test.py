import json
import logging
import uuid

from django.http import HttpResponse
from django.views import View

from api.models import AssessmentTestUser, AssessmentTestAction

logger = logging.getLogger('logdna')


class SaveAction(View):
    def post(self, request):
        data = request.POST.dict()
        if not data.get('client_id'):
            data['client_id'] = str(uuid.uuid4())
        if not data.get('cookie_id'):
            data['cookie_id'] = str(uuid.uuid4())

        data['user_agent'] = request.META.get('HTTP_USER_AGENT', '')
        try:
            if data['score_detail']:
                data['score_detail'] = json.loads(data['score_detail'])
            AssessmentTestAction.new(data)
            if data.get('action') == 'close':
                AssessmentTestUser.update_or_create(data)
            return HttpResponse(json.dumps({
                'client_id': data['client_id'],
                'cookie_id': data['cookie_id']
            }),
            content_type='application/json', status=200)
        except json.decoder.JSONDecodeError as e:
            return HttpResponse(json.dumps({'error': str(e)}),
                                content_type='application/json', status=400)
        except (ValueError, TypeError) as e:
            return HttpResponse(json.dumps({'error': str(e)}),
                                content_type='application/json', status=400)
