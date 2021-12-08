from django.db import models
from django.contrib.postgres.fields import JSONField


# Create your models here.
class Configuration(models.Model):
    name = models.CharField(max_length=100, unique=True)
    info = JSONField(null=True, blank=True)

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
