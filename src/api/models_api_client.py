import copy
import json
import re
import uuid
from datetime import timedelta

from django.contrib.postgres.fields import JSONField
from django.db import models, IntegrityError, transaction
from django.db.models import F
from django.utils import timezone
from django.conf import settings

from api.models import ElsaModel
from logs.logger import ELSALog
from logs.message import build_message

AI_TUTOR_CONFIG_MESSAGE = {
    'event': 'start',
    'event_id': 0,
    'config': {
        'data_logging': False,
        'role_play_menu': True,
        'auto_tts_roles': ['tutor', 'actor']
    },
    'user_info': {
        'first_language': 'en',
        'feedback_language': 'vi',
        'target_language': 'vi'
    }
}
scenarios = [
    {
        'name': 'Job Interview',
        'image': 'https://d1t11jpd823i7r.cloudfront.net/experience/job-interview-new.png',
        'configMessage': {
            'standalone_scenario_id': '0004_interview',
            **AI_TUTOR_CONFIG_MESSAGE
        }
    },
    {
        'name': 'Asking for directions',
        'image': 'https://d1t11jpd823i7r.cloudfront.net/experience/ask-for-directions-new.png',
        'configMessage': {
            'standalone_scenario_id': '0004_interview',
            **AI_TUTOR_CONFIG_MESSAGE
        }
    },
    {
        'name': 'Shopping at a market',
        'image': 'https://d1t11jpd823i7r.cloudfront.net/experience/shopping-at-the-mall-new.png',
        'configMessage': {
            'standalone_scenario_id': '0004_interview',
            **AI_TUTOR_CONFIG_MESSAGE
        }
    },
    {
        'name': 'Chat with a friend',
        'image': 'https://d1t11jpd823i7r.cloudfront.net/experience/chat-with-a-friend-new.png',
        'configMessage': {
            'standalone_scenario_id': '0004_interview',
            **AI_TUTOR_CONFIG_MESSAGE
        }
    },
    {
        'name': 'My own scenario',
        'image': 'https://d1t11jpd823i7r.cloudfront.net/experience/my-own-scenario-new.png',
        'configMessage': {
            'standalone_scenario_id': '0004_interview',
            **AI_TUTOR_CONFIG_MESSAGE
        }
    },
    {
        'name': 'Surprise me',
        'image': 'https://d1t11jpd823i7r.cloudfront.net/experience/surprise-me-new.png',
        'configMessage': {
            'standalone_scenario_id': '0004_interview',
            **AI_TUTOR_CONFIG_MESSAGE
        }
    }
]


def add_new_user_licenses(client_id, user_id):
    try:
        APIClient.count_licences(client_id)
    except Exception as e:
        msg = build_message(function_name='add_new_user_licenses', step_purpose='update client datatable')
        ELSALog().critical(msg, extra={'client_id': client_id, 'user_id': user_id}, exp=e)
    try:
        APIClientUser.new(client_id=client_id, user_id=user_id)
    except:
        msg = build_message(function_name='add_new_user_licenses', step_purpose='add new client user to database')
        ELSALog().critical(msg, extra={'client_id': client_id, 'user_id': user_id}, exp=e)


def get_client(client_id):
    return APIClient.get_client(client_id)


class APIClient(ElsaModel):
    unique_fields = ['client_id']
    client_id = models.CharField(max_length=100, unique=True)
    api_key = models.CharField(max_length=500)
    licences = models.IntegerField(default=0, blank=True)
    used_licences = models.IntegerField(default=0, blank=True)

    @classmethod
    def new(cls, **kwargs):
        fields = ['api_key', 'client_id']
        return cls._new(fields, **kwargs)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['api_key', 'client_id']
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def get_client(cls, client_id):
        try:
            rec = cls.objects.get(client_id=client_id)
        except cls.DoesNotExist:
            return {}
        return {
            'data': rec.data,
            'api_key': rec.api_key,
            'client_id': rec.client_id,
            'licences': rec.licences,
            'used_licences': rec.used_licences
        }

    @classmethod
    def count_licences(cls, client_id):
        cls.objects.get(client_id=client_id).update(used_licences=F('used_licences') + 1)

    @classmethod
    def get_all(cls):
        try:
            _all = cls.objects.all().values()
            return {
                _.client_id: _ for _ in _all
            }
        except:
            return {}


class APIClientUser(ElsaModel):
    unique_fields = ['client_id', 'user_id']
    client_id = models.CharField(max_length=100)
    user_id = models.CharField(max_length=256)
    active = models.BooleanField(default=True)
    playing = models.IntegerField(default=0)

    class Meta:
        unique_together = ['client_id', 'user_id']

    @classmethod
    def new(cls, **kwargs):
        fields = ['client_id', 'user_id']
        return cls._new(fields, **kwargs)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['client_id', 'user_id']
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def get_client_user(cls, client_id, user_id):
        try:
            rec = cls.objects.get(client_id=client_id, user_id=user_id)
            return {
                'data': rec.data,
                'client_id': rec.client_id,
                'user_id': rec.user_id,
                'active': rec.active,
                'playing': rec.playing
            }
        except cls.DoesNotExist:
            return None

    @classmethod
    def count_playing(cls, client_id, user_id):
        cls.objects.get(client_id=client_id, user_id=user_id).update(playing=F('playing') + 1)
