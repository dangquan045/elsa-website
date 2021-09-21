from django.db import models


class HtmlCacheKeys(models.Model):
    path = models.CharField(max_length=100)
    keys = models.CharField(max_length=200, unique=True)

    class Meta:
        indexes = [
            models.Index(fields=['path'], name='cache_path_idx'),
        ]

    @classmethod
    def get_keys(cls, path):
        return cls.objects.filter(path=path).values()
