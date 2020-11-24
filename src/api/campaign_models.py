import json
import re
import uuid

from django.db import models, IntegrityError
from datetime import timedelta

from django.db.models import F
from django.utils import timezone
from django.contrib.postgres.fields import JSONField
from .models import ElsaModel


def next_days():
    return timezone.now() + timedelta(days=1)


class VipWaitingList(ElsaModel):
    unique_fields = ['email']
    email = models.CharField(max_length=100, unique=True)
    invite_number = models.IntegerField(default=0)
    invite_id = models.CharField(max_length=160, unique=True)

    class Meta:
        indexes = [
            models.Index(fields=['invite_number'], name='invite_number_idx')
        ]

    @classmethod
    def gen_new_id(cls):
        _id = f"vip-{str(uuid.uuid4()).replace('-', '')[:6]}"
        while cls._get_one(referral_id=_id):
            _id = f"vip-{str(uuid.uuid4()).replace('-', '')[:6]}"
        return _id

    @classmethod
    def new(cls, **kwargs):
        fields = ['email', 'referral_id']
        kwargs['referral_id'] = cls.gen_new_id()
        return cls._new(fields, **kwargs)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['email', 'referral_id']
        kwargs['referral_id'] = cls.gen_new_id()
        return cls._get_or_create(fields, **kwargs)
