__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import os

import redis
from dynaconf import Dynaconf
from redis.exceptions import ConnectionError

logger = logging.getLogger(__name__)
crm_envar_settings = Dynaconf(envvar_prefix="ZOHO_CRM", load_dotenv=True)


def mem_cache_handle() -> redis.Redis:
    try:
        mem_cache = redis.Redis(
            host=os.getenv('REDIS_DB_HOST'),
            port=6379,
            db=1,
        )
    except ConnectionError as er:
        raise er

    return mem_cache
