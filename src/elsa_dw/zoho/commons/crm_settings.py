__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import os

import redislite
import redislite.patch

import redis
from dynaconf import Dynaconf
from redis.exceptions import ConnectionError
from django.conf import settings

logger = logging.getLogger(__name__)
crm_envar_settings = Dynaconf(envvar_prefix="ZOHO_CRM", load_dotenv=True)


def mem_cache_handle() -> redis.Redis:
    # if os.getenv('ENVIRON') == 'DEV' or os.getenv('IS_GITLAB_CI'):
    #     redislite.patch.patch_redis(settings.REDIS_DB_FILE)
    #     mem_cache = redislite.Redis(settings.REDIS_DB_FILE, decode_responses=True)
    # else:
    #     mem_cache = redis.Redis(
    #         host=os.getenv('REDIS_DB_HOST'),
    #         port=6379,
    #         db=1,
    #         decode_responses=True
    #     )

    try:
        mem_cache = redis.Redis(
            host=os.getenv('REDIS_DB_HOST'),
            port=6379,
            db=1,
        )
    except ConnectionError as er:
        raise er

    return mem_cache
