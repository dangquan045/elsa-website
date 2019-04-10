from django.db import models
import datetime
from datetime import timedelta
from django.utils import timezone

# Create your models here.

class Token(models.Model):

    access_token = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.access_token
    
    def is_expired(self):
        now = timezone.now()
        expiry = timedelta(seconds=3500)
        return (now - self.created) >= expiry
    
