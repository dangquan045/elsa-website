import boto3
import json
import logging
from django.conf import settings
logger = logging.getLogger('logdna')


s3 = boto3.client(
    "s3", region_name="us-west-2",
     aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
)

currency_ratio = {}


def update_data():
    global currency_ratio
    currency_ratio = get_file(settings.CURRENCY_FILE, settings.ELSA_CONFIG_BUCKET, settings.CURRENCY_RATIO)
    # print(f'Currency ratio: \n {currency_ratio}')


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


update_data()


if __name__=="__main__":
    print(get_file('ratio.json', 'elsa-config', 'catalog/ratio.json'))
