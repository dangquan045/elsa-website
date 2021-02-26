import json
import logging
import uuid
from django.contrib.postgres.fields import JSONField
from django.db import models
from django.http import HttpResponse
from django.views import View

# from api.models import AssessmentTestUser, AssessmentTestAction

logger = logging.getLogger(__name__)


class AssessmentTestUser(models.Model):
    client_id = models.CharField(unique=True, max_length=36)
    cookie_id = models.CharField(null=True, max_length=36)
    elsa_id = models.CharField(null=True, max_length=36)
    crm_id = models.CharField(null=True, max_length=36)
    user_agent = models.CharField(null=True, max_length=300)
    user_info = JSONField(null=True)
    campaign_info = JSONField(null=True)
    payment_info = JSONField(null=True)
    extra_info = JSONField(null=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    @classmethod
    def new(cls, data):
        if not data.get('client_id'):
            raise ValueError('missing client id')
        fields = ['client_id', 'cookie_id', 'user_agent', 'user_info',
                  'campaign_info', 'extra_info', 'elsa_id', 'crm_id']
        model_data = {key: data.get(key, '') for key in fields}
        model_data['user_agent'] = model_data['user_agent'][:300]
        return cls.objects.create(**model_data)

    @classmethod
    def update_or_create(cls, data):
        if not data.get('client_id'):
            raise ValueError('missing client id')
        fields = ['client_id', 'cookie_id', 'user_agent', 'user_info',
                  'campaign_info', 'extra_info', 'elsa_id', 'crm_id']
        model_data = {key: data.get(key, '') for key in fields}
        model_data['user_agent'] = model_data['user_agent'][:300]
        return cls.objects.update_or_create(defaults=model_data, client_id=data.get('client_id'))


class AssessmentTestAction(models.Model):
    client_id = models.CharField(max_length=36)
    test_id = models.CharField(null=True, max_length=36)
    sentence_id = models.CharField(null=True, max_length=36)
    sentence = models.CharField(null=True, max_length=360)
    score = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    score_detail = JSONField(null=True)
    action = models.CharField(null=True, max_length=10)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    @classmethod
    def new(cls, data):
        if not data.get('client_id'):
            raise ValueError('missing client id')
        fields = ['client_id', 'test_id', 'sentence_id', 'sentence',
                  'score', 'score_detail', 'action']
        model_data = {key: data.get(key, '') for key in fields}
        return cls.objects.create(**model_data)

    @classmethod
    def update_or_create(cls, data):
        if not data.get('client_id'):
            raise ValueError('missing client id')
        fields = ['client_id', 'test_id', 'sentence_id', 'sentence',
                  'score', 'score_detail', 'action']
        unique_fields = ['client_id', 'test_id', 'sentence_id']
        model_data = {key: data.get(key, '') for key in fields}
        unique_data = {key: data.get(key, '') for key in unique_fields}
        return cls.objects.update_or_create(defaults=model_data, **unique_data)


class SaveAction(View):
    def post(self, request):
        data = request.POST.dict()
        if not data.get('client_id'):
            data['client_id'] = str(uuid.uuid4())
        if not data.get('cookie_id'):
            data['cookie_id'] = str(uuid.uuid4())
        return HttpResponse(json.dumps({
            'client_id': data['client_id'],
            'cookie_id': data['cookie_id']
        }),
            content_type='application/json', status=200)

        # data['user_agent'] = request.META.get('HTTP_USER_AGENT', '')
        # try:
        #     if data['score_detail']:
        #         data['score_detail'] = json.loads(data['score_detail'])
        #     AssessmentTestAction.new(data)
        #     if data.get('action') == 'close':
        #         AssessmentTestUser.update_or_create(data)
        #     return HttpResponse(json.dumps({
        #         'client_id': data['client_id'],
        #         'cookie_id': data['cookie_id']
        #     }),
        #     content_type='application/json', status=200)
        # except json.decoder.JSONDecodeError as e:
        #     return HttpResponse(json.dumps({'error': str(e)}),
        #                         content_type='application/json', status=400)
        # except (ValueError, TypeError) as e:
        #     return HttpResponse(json.dumps({'error': str(e)}),
        #                         content_type='application/json', status=400)
