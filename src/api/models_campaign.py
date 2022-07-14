import random
import string
import uuid
from datetime import timedelta

from django.db import models
from django.utils import timezone
from django.db import transaction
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


class CampaignRegistration(ElsaModel):
    feature = 'iphone12_2020'
    unique_fields = ['email', 'campaign_code']
    campaign_code = models.CharField(max_length=100)
    email = models.CharField(max_length=100)
    invite_number = models.IntegerField(default=0)
    invite_link = models.CharField(max_length=160, unique=True, null=True)
    order = models.IntegerField(default=0)
    lang = models.CharField(max_length=6, default='en')

    class Meta:
        indexes = [
            models.Index(fields=['email', 'campaign_code'], name='campaign_registration_idx'),
        ]

    def get_referral_id(self):
        return f'{self.campaign_code}:{self.lang}:{self.get_order()}:{self.email}'

    def get_order(self):
        return self.id
        # if not self.order:
        #     # self.order = self.id + 81 + (self.id - 1700) * 7 + random.randint(1, 6)
        #     self.order = self.id + 23700 - 4438
        # if self.order < 0:
        #     self.order = self.id + 81
        # return self.order

    @classmethod
    def get_by_camp_email(cls, email, campaign_code):
        return cls._get_one(email=email, campaign_code=campaign_code)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['email', 'lang', 'campaign_code']
        obj, created = cls._get_or_create(fields, **kwargs)
        order = obj.get_order()
        obj.order = order
        invite_link = cls.gen_deep_link(kwargs['email'], order, kwargs["campaign_code"], kwargs.get('lang', 'en'))
        obj.invite_link = invite_link
        obj.save()
        return obj, created

    @classmethod
    def gen_deep_link(cls, email, id, campaign_code, lang='en'):
        _url = 'https://elsaspeak.com/iphone-12'
        url = {
            'ja': 'https://elsaspeak.com/iphone-12-ja',
            'vi': 'https://elsaspeak.com/iphone-12-vi',
        }
        return CreateReferralLink(
            email,
            f'{campaign_code}:{lang}:{id}:{email}',
            campaign_code,
            cls.feature,
            og={
                'description': 'Download the ELSA app and register for an account for a chance to win an iPhone 12 for FREE.',
                'image_url': 'https://elsaspeak.com/assets/img/backgrounds/facebook_banner-01.png',
                'title': "ELSA - Speak English fluently, easily, confidently",
            },
            desktop_url=url.get(lang, _url)
        ).link


class CampaignActionType(ElsaModel):
    action_name = models.CharField(max_length=256)
    entry_number = models.IntegerField(default=0)
    camp_email_reg = models.ForeignKey(CampaignRegistration, on_delete=models.CASCADE)

    class Meta:
        indexes = [
            models.Index(fields=['camp_email_reg'], name='camp_email_reg_idx'),
            models.Index(fields=['camp_email_reg', 'action_name'], name='camp_action_idx'),
        ]

    @classmethod
    def get_by_camp_email(cls, camp_email_reg):
        return cls.objects.filter(camp_email_reg=camp_email_reg)

    @classmethod
    def create_action(cls, action_name, entry_number, camp_email_reg):
        signup_action = CampaignActionType()
        signup_action.action_name = action_name
        signup_action.entry_number = entry_number
        signup_action.camp_email_reg_id = camp_email_reg
        obj = signup_action.save()
        return obj

    @classmethod
    def get_by_email_action_name(cls, camp_email_reg, action_name):
        return cls._get_one(camp_email_reg=camp_email_reg, action_name=action_name)


class CampaignEntryIDs(ElsaModel):
    unique_fields = ["entry_id"]
    entry_id = models.CharField(max_length=100)
    camp_email_reg = models.ForeignKey(CampaignRegistration, on_delete=models.CASCADE)


class CampaignK12Registration(ElsaModel):
    unique_fields = ['email', 'campaign_code']
    campaign_code = models.CharField(max_length=100)
    email = models.CharField(max_length=100)
    deal_name = models.CharField(max_length=100, null=True, blank=True)
    referrals_count = models.IntegerField(default=0)
    invite_id = models.CharField(max_length=160, unique=True)
    lang = models.CharField(max_length=6, default='en')

    class Meta:
        indexes = [
            models.Index(fields=['email', 'campaign_code'], name='campaign_registrationk12_idx'),
        ]

    def get_referral_id(self):
        return f'{self.campaign_code}:{self.lang}:{self.email}'

    @classmethod
    def gen_new_id(cls):
        _id = f"k12-{str(uuid.uuid4()).replace('-', '')[:10]}"
        while cls._get_one(invite_id=_id):
            _id = f"k12-{str(uuid.uuid4()).replace('-', '')[:10]}"
        return _id

    @classmethod
    def get_by_camp_email(cls, email, campaign_code):
        return cls._get_one(email=email, campaign_code=campaign_code)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['email', 'deal_name', 'lang', 'campaign_code', 'invite_id']
        kwargs['invite_id'] = cls.gen_new_id()
        obj, created = cls._get_or_create(fields, **kwargs)
        return obj, created

    @classmethod
    def get_by_invite_id(cls, invite_id):
        return cls._get_one(invite_id=invite_id)


class CampaignK12EntryIDs(ElsaModel):
    unique_fields = ["entry_id"]
    deal_email = models.CharField(max_length=100, null=True, blank=True)
    deal_name = models.CharField(max_length=100, null=True, blank=True)
    entry_id = models.CharField(max_length=100, unique=True)
    order_entry = models.IntegerField(default=0) 
    camp_email_reg = models.ForeignKey(CampaignK12Registration, on_delete=models.CASCADE, null=True)

    @classmethod
    def gen_new_entry_id(cls):
        prefix_code = "K12REF"
        last_entry = cls.objects.last()
        if last_entry:
            order_entry = last_entry.order_entry + 1
            entry_id = f"{prefix_code}-{order_entry:06d}"
        else:
            order_entry = 1
            entry_id = "K12REF-000001"
        return order_entry, entry_id

    @classmethod
    def get_lottery_code_by_camp_email(cls, camp_email_id):
        return cls.objects.filter(camp_email_reg=camp_email_id)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['deal_email', 'deal_name', 'camp_email_reg', 'order_entry', 'entry_id']
        kwargs['order_entry'], kwargs['entry_id'] = cls.gen_new_entry_id()
        try:
            obj, created = cls._get_or_create(fields, **kwargs)
        except Exception:
            kwargs['order_entry'], kwargs['entry_id'] = cls.gen_new_entry_id()
            obj, created = cls._get_or_create(fields, **kwargs)
        return obj, created


    @classmethod
    def filter_update(cls, deal_email, deal_name, camp_email_reg):
        try:
            with transaction.atomic():
                obj = cls.objects.select_for_update(skip_locked=True).filter(camp_email_reg__isnull=True).first()
                if obj:
                    obj.deal_email = deal_email
                    obj.deal_name = deal_name
                    obj.camp_email_reg = camp_email_reg
                    obj.save()
                return obj
        except:
            return None

