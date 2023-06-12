import os
import redislite
import redislite.patch
import redis
# from redis_collections import Dict (sync not work)
from django.conf import settings

if settings.ENVIRON == 'DEV' or os.getenv('IS_GITLAB_CI'):
    redislite.patch.patch_redis(settings.REDIS_DB_FILE)
    mem_cache = redislite.Redis(settings.REDIS_DB_FILE, decode_responses=True)
else:
    mem_cache = redis.Redis(
        host=settings.REDIS_DB_HOST,
        port=settings.REDIS_DB_PORT,
        db=settings.REDIS_DB_DB,
        decode_responses=True
    )
