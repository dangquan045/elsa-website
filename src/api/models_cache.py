from django.db import models


class HtmlCacheKeys(models.Model):
    path = models.CharField(max_length=100)
    key = models.CharField(max_length=200, unique=True)

    class Meta:
        indexes = [
            models.Index(fields=['path'], name='cache_path_idx'),
        ]

    @classmethod
    def get_keys(cls, path):
        return cls.objects.filter(path=path).values_list('key', flat=True)

    @classmethod
    def save_key(cls, path, key):
        model_data = {
            'key': key,
            'path': path
        }
        unique_data = {'key': key}
        return cls.objects.update_or_create(defaults=model_data, **unique_data)
