from django.db import models

# Create your models here.
from api.models import ElsaModel


class LogEvent(ElsaModel):
    user = models.CharField(max_length=100)
    ip = models.CharField(max_length=100)
    scope = models.CharField(max_length=100)

    @classmethod
    def new(cls, **kwargs):
        fields = ['user', 'ip', 'scope']
        return cls._new(fields, **kwargs)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['user', 'ip', 'scope']
        return cls._get_or_create(fields, **kwargs)