import os
import time
from datetime import datetime

import boto3
import json
import logging
from django.conf import settings
from elsawebsite.utils.redis import mem_cache
logger = logging.getLogger('logdna')
price_cache_last_time = datetime.now().strftime('%Y%m%d-%H:%M:%S')
with open(settings.PRICE_FILE, 'r') as _data:
    try:
        price_data = json.load(_data)
    except:
        raise


s3 = boto3.client(
    "s3", region_name="us-west-2",
     aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
)


def currency_ratio():
    try:
        return {
            'success': 1,
            'quotes': mem_cache.hgetall("currency_ratio_quotes") or {},
        }
    except:
        with open(settings.CURRENCY_FILE, 'r') as data:
            try:
                currency_data = json.load(data)
                return {
                    'success': 1,
                    'quotes': currency_data.get('quotes', {}),
                }
            except:
                raise


def update_data():
    _currency_ratio = get_file(settings.CURRENCY_FILE, settings.ELSA_CONFIG_BUCKET, settings.CURRENCY_RATIO)
    if _currency_ratio and _currency_ratio.get('quotes'):
        mem_cache.hmset('currency_ratio_quotes', _currency_ratio['quotes'])


def price():
    global price_cache_last_time
    global price_data
    _price_cache_last_time = mem_cache.get('price_cache_last_time')
    print('_cache_object_time', _price_cache_last_time)
    print('price_cache_last_time', price_cache_last_time)
    if _price_cache_last_time > price_cache_last_time:
        _cache_object = mem_cache.hgetall("price_data") or {}
        price_cache_last_time = _cache_object.get('time', '')
        update_object(price_data, json.loads(_cache_object.get('data', '{}')))
    return price_data


def update_object(obj, data):
    """
    Update a dict but keep its first level descendants pointer unchanged
    """
    logger.info('Updating price data')
    for key in data:
        if key in obj:
            if type(data[key]) == list:
                obj[key].clear()
                obj[key].extend(data[key])
            else:
                obj[key].update(data[key])
        else:
            obj[key] = data[key]


def update_price_data():
    global price_cache_last_time
    global price_data
    _price_data = get_file(settings.PRICE_FILE, settings.ELSA_CONFIG_BUCKET, settings.PRICE_S3_KEY)
    if _price_data:
        _price_cache_last_time = datetime.now().strftime('%Y%m%d-%H:%M:%S')
        update_object(price_data, _price_data)
        _cache_object = {
            'data': json.dumps(_price_data),
            'time': _price_cache_last_time
        }
        mem_cache.hmset('price_data', _cache_object)
        mem_cache.set('price_cache_last_time', _price_cache_last_time)


def get_file(filename, bucket, key):
    try:
        s3.download_file(bucket, key, filename)
    except:
        logger.exception('Update currency ratio')
    with open(filename, 'r') as data:
        try:
            return json.load(data)
        except:
            logger.exception('Currency ratio bad data')
            return {}


try:
    if settings.ENVIRON in ['DEV', 'PROD', 'STG'] and not os.getenv('IS_GITLAB_CI'):
        update_data()
        update_price_data()
except:  # avoid error in ci
    pass


if __name__=="__main__":
    print(get_file('ratio.json', 'elsa-config', 'catalog/ratio.json'))
