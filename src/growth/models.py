from django.db import models
from django.contrib.postgres.fields import JSONField
from django.utils import timezone
from datetime import timedelta


def expired():
    return timezone.now() + timedelta(days=30)


class JSONFieldOld(JSONField):
    def db_type(self, connection):
        return 'json'


# Create your models here.
class PageConfig(models.Model):
    url_id = models.CharField(max_length=100, unique=True)
    active = models.IntegerField(default=1, null=True, blank=True)
    info = JSONField(null=True, blank=True)
    # info2 = JSONFieldOld(null=True, blank=True)

    effective = models.DateTimeField(default=timezone.now)
    expire = models.DateTimeField(default=expired)

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
