import os

import boto3
import json
import logging
from django.conf import settings
from elsawebsite.utils.redis import mem_cache
logger = logging.getLogger('logdna')


s3 = boto3.client(
    "s3", region_name="us-west-2",
     aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
)


def currency_ratio():
    return {
        'success': 1,
        'quotes': mem_cache.hgetall("currency_ratio_quotes") or {},
    }


def update_data():
    _currency_ratio = get_file(settings.CURRENCY_FILE, settings.ELSA_CONFIG_BUCKET, settings.CURRENCY_RATIO)
    if _currency_ratio and _currency_ratio.get('quotes'):
        mem_cache.hmset('currency_ratio_quotes', _currency_ratio['quotes'])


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
    if settings.ENVIRON == 'PROD' and not os.getenv('IS_GITLAB_CI'):
        update_data()
except:  # avoid error in ci
    pass


if __name__=="__main__":
    print(get_file('ratio.json', 'elsa-config', 'catalog/ratio.json'))
