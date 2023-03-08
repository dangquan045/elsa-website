import logging

from django.conf import settings
from django.db import models, transaction
from django.db.models import Count

from elsawebsite.utils.notification import notify_stakeholder

logger = logging.getLogger(__name__)


class ExternalCodeAbstract(models.Model):
    code = models.CharField(max_length=200, unique=True)
    code_type = models.CharField(max_length=200, null=True)
    # example: yola_code_1y, yola_code_3y. Each code_type become an basic product
    used = models.BooleanField(default=False)
    referent_id = models.CharField(max_length=200, null=True)  # id of any transaction related to the row

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @classmethod
    def get_next_one(cls, referent_id=None, code_type=None):
        try:
            with transaction.atomic():
                code_type = code_type or 'yola_code_1y'
                next_one = cls.objects.select_for_update(skip_locked=True).filter(used=False, code_type=code_type).first()
                if next_one:
                    next_one.used = True
                    if referent_id:
                        next_one.referent_id = str(referent_id)[:200]
                    next_one.save()
                return next_one
        except:
            logger.exception(f'{cls.__name__} get_next_one, referent_id {referent_id}')
            return None

    @classmethod
    def get_remain_number(cls):
        q = cls.objects.values('code_type').filter(used=False).annotate(count=Count('id'))
        for i in q:
            if i['count'] < 500:
                notify_stakeholder(settings.YOLA_SLACK_CHANNEL, "Yola voucher number notification", f"Number of remaining {i['code_type']}: {i['count']}")


class YolaActivationCode(ExternalCodeAbstract):
    class Meta:
        indexes = [
            models.Index(fields=['used'], name='yolaactivationcode_flag'),
            models.Index(fields=['used', 'code_type'], name='yolaactivationcode_type'),
        ]