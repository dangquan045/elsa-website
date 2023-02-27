from django.db import models
from django.contrib.postgres.fields import JSONField
import logging

logger = logging.getLogger(__name__)


# Create your models here.
class Configuration(models.Model):
    name = models.CharField(max_length=100, unique=True)
    info = JSONField(null=True, blank=True)

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)


# Create your models here.
class RevenueTrackingSheet(models.Model):
    year = models.IntegerField(unique=True)
    sheet_id = models.CharField(max_length=100)

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    @classmethod
    def get_all(cls):
        try:
            _all = cls.objects.all()
            return {
                _.year: _.sheet_id for _ in _all
            }
        except:
            logger.exception('Can not get revenue sheet info')
            return {}


class AdminIp(models.Model):
    ip = models.CharField(max_length=100, unique=True)
    who = models.CharField(max_length=100)

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    @classmethod
    def get_all(cls):
        try:
            _all = cls.objects.all().values_list('ip', flat=True)
            return _all
        except:
            return []
