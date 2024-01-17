import json
import os

from django.conf import settings

from configuration.models import Configuration
from elsawebsite.utils import s3, ELSA_INFO
import logging
from datetime import datetime, timedelta
logger = logging.getLogger(__name__)


def cache_key(name):
    return f'configuration_{name}'


CONFIGURATION_GLOBAL_KEY = cache_key('global')
CONFIGURATION_DEV = cache_key('dev')
_CACHE_LAST_TIME = datetime.now().strftime('%Y%m%d-%H:%M:%S')
CONSTANT_INTERVAL = 10  # unit: seconds. Purpose: To reduce redis access
CONFIGURATION_CACHE_LAST_TIME = {
    CONFIGURATION_GLOBAL_KEY: _CACHE_LAST_TIME,
    CONFIGURATION_DEV: _CACHE_LAST_TIME
}
CONFIGURATION_DATA = {
    CONFIGURATION_GLOBAL_KEY: {},
    CONFIGURATION_DEV: {}
}


def cache_last_time_key(key):
    return f'{key}_cache_last_time'


def pass_constant_interval(key=CONFIGURATION_GLOBAL_KEY):
    global _CACHE_LAST_TIME
    current_time = datetime.now()
    new_time = current_time - timedelta(seconds=CONSTANT_INTERVAL)
    formatted_time = new_time.strftime('%Y%m%d-%H:%M:%S')
    if formatted_time > _CACHE_LAST_TIME:
        return True
    return False


def configuration(key=CONFIGURATION_GLOBAL_KEY, ignore_constant_interval=False):
    # TODO: using socket to listen new change
    global CONFIGURATION_CACHE_LAST_TIME
    global CONFIGURATION_DATA
    global _CACHE_LAST_TIME
    if ignore_constant_interval or pass_constant_interval(key):
        # more than CONSTANT_INTERVAL seconds has passed since the last redis accessing
        _configuration_cache_last_time = s3.get_cache_string(cache_last_time_key(key))
        if _configuration_cache_last_time > CONFIGURATION_CACHE_LAST_TIME[key]:
            _cache_object = s3.get_cache_json(key)
            CONFIGURATION_CACHE_LAST_TIME[key] = _cache_object.get('time', '')
            s3.update_object(CONFIGURATION_DATA[key], json.loads(_cache_object.get('data', '{}')))
        _CACHE_LAST_TIME = datetime.now().strftime('%Y%m%d-%H:%M:%S')
    return CONFIGURATION_DATA[key]


def update_configuration(_configuration_data, key=CONFIGURATION_GLOBAL_KEY):
    global CONFIGURATION_CACHE_LAST_TIME
    global CONFIGURATION_DATA
    _configuration_cache_last_time = datetime.now().strftime('%Y%m%d-%H:%M:%S')
    s3.update_object(CONFIGURATION_DATA[key], _configuration_data)
    _cache_object = {
        'data': json.dumps(_configuration_data),
        'time': _configuration_cache_last_time
    }
    s3.set_cache_json(key, _cache_object)
    s3.set_cache_string(cache_last_time_key(key), _configuration_cache_last_time)


def get_elsa_info():
    return configuration().get('app') or ELSA_INFO


try:
    if settings.ENVIRON in ['DEV', 'PROD', 'STG'] and not os.getenv('IS_GITLAB_CI'):
        try:
            configuration(ignore_constant_interval=True)
        except:
            pass
        if not CONFIGURATION_DATA[CONFIGURATION_GLOBAL_KEY]:
            try:
                data = Configuration.objects.get(id=1)
                update_configuration(data.info)
            except:
                pass
except:  # avoid error in ci
    raise

try:
    if settings.ENVIRON in ['DEV', 'PROD', 'STG'] and not os.getenv('IS_GITLAB_CI'):
        try:
            configuration(key=CONFIGURATION_DEV, ignore_constant_interval=True)
        except:
            pass
        if not CONFIGURATION_DATA[CONFIGURATION_DEV]:
            try:
                data = Configuration.objects.get(id=2)
                update_configuration(data.info, key=CONFIGURATION_DEV)
            except:
                pass
except:  # avoid error in ci
    raise