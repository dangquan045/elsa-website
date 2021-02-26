from datetime import timedelta
from django.utils import timezone
from django.db import models
import datetime


# Create your models here.
class Token(models.Model):
    access_token = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.access_token

    def is_expired(self):
        expiry = timedelta(hours=12).total_seconds()
        return (timezone.now() - self.updated).total_seconds() >= expiry


class Shipment(models.Model):
    dhl_id = models.CharField(max_length=200, primary_key=True, default=None)
    delivery_status = models.CharField(max_length=5)
    remitted = models.BooleanField(db_index=True, default=False)
    fpt_sms_order_id = models.CharField(max_length=200, unique=True, default=None, null=True)
    partner = models.CharField(max_length=20, default=None, null=True)  # default None ~ dhl
    delivery_message = models.CharField(max_length=200, default=None, null=True)

    created = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    last_modified = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['remitted', 'partner', 'delivery_status'], name='dhl_shipment_idx'),
        ]

    def __str__(self):
        return self.dhl_id
