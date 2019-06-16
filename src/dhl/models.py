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

	id = models.CharField(max_length=200, primary_key=True)
	delivery_status = models.CharField(max_length=5)
	remitted = models.BooleanField(db_index=True, default=False)
	created = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return self.id
