import json
import re
import uuid
import random

from django.db import models, IntegrityError
from datetime import timedelta

from django.db.models import F
from django.utils import timezone
from django.contrib.postgres.fields import JSONField

from elsawebsite.utils.branchio import CreateReferralLink
from .models import ElsaModel


def next_days():
    return timezone.now() + timedelta(days=1)


class VipWaitingList(ElsaModel):
    campaign = 'VIPEvent_2020'
    feature = 'vipevent'
    unique_fields = ['email']
    email = models.CharField(max_length=100, unique=True)
    invite_number = models.IntegerField(default=0)
    invite_id = models.CharField(max_length=160, unique=True)
    invite_link = models.CharField(max_length=160, unique=True, null=True)
    order = models.IntegerField(default=0)
    lang = models.CharField(max_length=6, default='en')

    class Meta:
        indexes = [
            models.Index(fields=['invite_number'], name='invite_number_idx')
        ]

    @classmethod
    def gen_new_id(cls):
        _id = f"vip-{str(uuid.uuid4()).replace('-', '')[:10]}"
        while cls._get_one(invite_id=_id):
            _id = f"vip-{str(uuid.uuid4()).replace('-', '')[:10]}"
        return _id

    def get_referral_id(self):
        return f'{self.campaign}:{self.lang}:{self.get_order()}:{self.email}'

    def get_order(self):
        if not self.order:
            # self.order = self.id + 81 + (self.id - 1700) * 7 + random.randint(1, 6)
            self.order = self.id + 23700 - 4438
        if self.order < 0:
            self.order = self.id + 81
        return self.order

    @classmethod
    def gen_deep_link(cls, email, id, lang='en'):
        _url = 'https://elsaspeak.com/vip'
        url = {
            'ja': 'https://elsaspeak.com/vip-ja',
            'vi': 'https://elsaspeak.com/vip-vi',
        }
        return CreateReferralLink(
            email,
            f'{cls.campaign}:{lang}:{id}:{email}',
            cls.campaign,
            cls.feature,
            og={
                'description': 'ELSA opened up their VIP program for 2021 and you don’t want to miss this! ELSA is a free app that helps you speak English clearly and confidently. Become an ELSA VIP with me!',
                'image_url': 'https://elsaspeak.com/assets/img/backgrounds/facebook_banner-01.png',
                'title': "ELSA - Speak English fluently, easily, confidently",
            },
            desktop_url=url.get(lang, _url)
        ).link

    # @classmethod
    # def new(cls, **kwargs):
    #     fields = ['email', 'invite_id', 'invite_link']
    #     kwargs['invite_id'] = cls.gen_new_id()
    #     kwargs['invite_link'] = cls.gen_deep_link(kwargs['email'], random_number)
    #     return cls._new(fields, **kwargs)

    @classmethod
    def get(cls, email):
        return cls._get_one(email=email)

    @classmethod
    def get_by_id(cls, id):
        return cls._get_one(id=id)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['email', 'invite_id', 'lang']
        kwargs['invite_id'] = cls.gen_new_id()
        # kwargs['invite_link'] = cls.gen_deep_link(kwargs['email'])
        obj, created = cls._get_or_create(fields, **kwargs)
        order = obj.get_order()
        obj.order = order
        invite_link = cls.gen_deep_link(kwargs['email'], order, kwargs.get('lang', 'en'))
        obj.invite_link = invite_link
        obj.save()
        return obj, created
