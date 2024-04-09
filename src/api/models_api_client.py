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

CLIENT_PROD = {
    'Linguatec': {
        'api_key': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJrZXkiOiJVaTU4d05tYWhyV3FldHlOdTcxUlJKUkZjR1ZuamQ4SmZjMmJHM0tUTmVrPSIsInNhbHQiOiJlaXZMbmFnZExfXzNvWEJEZndzZmY1cHRUNTRLcnR5eFpyMVJWLUw4U2FzPSIsInRpbWVzdGFtcCI6MTcxMjY0MTU4MS43NjA3MjR9.E8I1RrgR3-0DyhKfL4bFMWG9Fno40s25DkokNR_1w3E',
        'client_id': 'Linguatec',
        'data': {
            'licences': 1000,
            'used_licences': 0
        }
    },
    'Elsa': {
        'api_key': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJrZXkiOiItalgzYllrb01pS2cydjFMYzNfSmtHSFM3alZJNlE4c21NNEVoWVVyV1J3PSIsInNhbHQiOiJpZGxCbURVSW1lNjViN181VEthUk5vdnVFdjRhZzc0R1lMY0NxcDhMd0pnPSIsInRpbWVzdGFtcCI6MTcxMjY1MTk1NS43NjkxODJ9.0zdetQTZqT80Tju-3BePdN8wzhqbNGdRlhrQWKDwjB8',
        'client_id': 'Elsa',
        'data': {
            'licences': 1000,
            'used_licences': 0
        }
    }

}

CLIENT_STAG = {
    'Linguatec': {
        'api_key': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJrZXkiOiJBdGdvSkh4eVJQQzJJYUFYRnNVcERvQ2c3Ylh0dFc0MzBYM0pJVWJJUnJVPSIsInNhbHQiOiJxejZnLXJMODE4WndxdzY0MkFYTDZDbVNvX1Jwel9XRjVpbVlEdUQtNEc4PSIsInRpbWVzdGFtcCI6MTcxMjY0NzI1MS4zMzI3Mzl9.kFaz0LFHnsEN7sxdabhCRSeHsADFOykFqo1dOar95u8',
        'client_id': 'Linguatec',
        'data': {
            'licences': 1000,
            'used_licences': 0
        }
    },
    'Elsa': {
        'api_key': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJrZXkiOiI3NFhKRUdvME9IbjJGcEpHbFR6cXNRZE1fMmh6QWxxd0F2b0xQek9CY1JrPSIsInNhbHQiOiJ1TmRZdkE5M2E0SVFZbFgzcGhVZEpzRGpEel9BUDV4bjk3V19EX3g3YXRVPSIsInRpbWVzdGFtcCI6MTcxMjY1MTgxNi44NTI5OTA5fQ.iXSfhkOwAkJLjtnoG66rdmiwQySr7RQ9o1z_N8JguNA',
        'client_id': 'Elsa',
        'data': {
            'licences': 1000,
            'used_licences': 0
        }
    }
}


def get_clients():
    if settings.ELSA_STAGE != 'production':
        return CLIENT_STAG
    else:
        return CLIENT_PROD


def get_client(client_id):
    return get_clients().get(client_id, {})


class APIClient(ElsaModel):
    unique_fields = ['client_id']
    client_id = models.CharField(max_length=100, unique=True)
    api_key = models.CharField(max_length=500)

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
        rec = cls.objects.get(client_id=client_id)
        fields = ['api_key', 'client_id']
        return {
            'data': rec.data,
            **{k: rec.get(k) for k in fields}
        }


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
        fields = ['client_id', 'user_id', 'active', 'playing']
        return cls._new(fields, **kwargs)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['client_id', 'user_id', 'active', 'playing']
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def get_client_user(cls, client_id):
        rec = cls.objects.get(client_id=client_id)
        fields = ['client_id', 'user_id', 'active', 'playing']
        return {
            'data': rec.data,
            **{k: rec.get(k) for k in fields}
        }
