from datetime import timedelta

from django.contrib.postgres.fields import JSONField
from django.db import models, transaction
from django.db.models import F
from django.utils import timezone


class AccessTradeCPQLModelAbstract(models.Model):
    crm_lead_id = models.CharField(max_length=200, unique=True)
    accesstrade_conversion_id = models.CharField(max_length=200, null=True)
    data = JSONField(null=True)
    update_history = JSONField(null=True)
    # qualified = models.BooleanField(default=False)
    # re_checked = models.BooleanField(default=False)
    qualified = models.IntegerField(default=0)
    re_checked = models.IntegerField(default=0)
    close = models.IntegerField(default=0)

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @classmethod
    def _get_one(cls, **kwargs):
        try:
            return cls.objects.get(**kwargs)
        except cls.DoesNotExist:
            return None

    @classmethod
    def get_one_by_crm_lead_id(cls, crm_lead_id):
        return cls._get_one(crm_lead_id=crm_lead_id)

    @classmethod
    def get_cron_check_records(cls):
        # https://elsacorp.atlassian.net/browse/WB-1743
        # wait for 2 week and recheck CRM reason V2 for cases that CRM reason V2 != E2
        return cls.objects.filter(close=0, re_checked__lt=2, created__lt=timezone.now() - timedelta(weeks=2))[:5]

    @classmethod
    def mark_item_close(cls, crm_lead_id, qualified=None, history_info=None):
        if qualified:
            if history_info:
                cls.objects.filter(crm_lead_id=crm_lead_id).update(close=1, qualified=qualified,
                                                                   update_history=history_info)
            else:
                cls.objects.filter(crm_lead_id=crm_lead_id).update(close=1, qualified=qualified)
        else:
            if history_info:
                cls.objects.filter(crm_lead_id=crm_lead_id).update(close=1, update_history=history_info)
            else:
                cls.objects.filter(crm_lead_id=crm_lead_id).update(close=1)

    @classmethod
    def new(cls, data):
        return cls.objects.create(**data)


class AccessTradeCPQLModel(AccessTradeCPQLModelAbstract):
    indexes = [
        models.Index(fields=['qualified', 're_checked', 'created'], name='accesstradecpql_cron'),
    ]


class AccessTradeCPQLModelHistory(AccessTradeCPQLModelAbstract):
    pass
