import os
import time
from datetime import datetime
from urllib.request import urlopen
import boto3
import json
import logging
from django.conf import settings

from elsawebsite.utils.currency_format import currency_mapping
from elsawebsite.utils.redis import mem_cache

logger = logging.getLogger(__name__)
price_cache_last_time = datetime.now().strftime('%Y%m%d-%H:%M:%S')
with open(settings.PRICE_FILE, 'r') as _data:
    try:
        price_data = json.load(_data)
    except:
        raise

s3 = None
if settings.AWS_SECRET_ACCESS_KEY:
    s3 = boto3.client(
        "s3", region_name="us-west-2",
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    )


def is_exist(key):
    return mem_cache.exists(key)


def set_cache_string(key, value, ttl=None):
    mem_cache.set(key, value, ex=ttl)


def get_cache_string(key):
    return mem_cache.get(key) or ''


def get_ttl(key):
    return mem_cache.ttl(key)


def increase_1(key):
    return mem_cache.incr(key)


def set_cache_json(key, value):
    # DeprecationWarning: Redis.hmset() is deprecated. Use Redis.hset() instead.
    try:
        mem_cache.hset(key, mapping=value)
    except:
        logger.exception('set_cache_json')
        mem_cache.hmset(key, value)


def increase_1_json(key, field):
    return mem_cache.hincrby(key, field)


def get_cache_json(key):
    return mem_cache.hgetall(key) or {}


def del_cache_key(key):
    del mem_cache[key]


def is_captcha():
    return mem_cache.get("is_captcha") == 'on'


IS_CAPTCHA = {
    'captcha': is_captcha()
}


def set_captcha(status):
    mem_cache.set('is_captcha', status)
    IS_CAPTCHA['captcha'] = status == 'on'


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

def get_subform_packages():
    with open(os.path.join(settings.MAIN_DIR, 'packages.json'), 'r') as _data:
        try:
            package_data = json.load(_data)
        except:
            package_data = None
    return package_data

class Converter:
    def convert_to_usd(self, amount, currency='usd'):
        if currency == 'usd':
            return amount
        ratio = self.get_usd_ratio(currency=currency)
        # print('-ratio', ratio)
        return self.convert_currency(amount, ratio, decimal=2)

    def ratio_convert_to_usd(self, amount, currency='usd'):
        if currency == 'usd':
            return 1, amount
        ratio = self.get_usd_ratio(currency=currency)
        # print('-ratio', ratio)
        return ratio, self.convert_currency(amount, ratio, decimal=2)

    def convert_usd_to_vnd(self, amount):
        ratio = self.get_usd_ratio('vnd')
        # logger.info(f'convert_usd_to_vnd {amount} type {type(amount)} {ratio} type {type(ratio)}')
        vnd_amount = round(float(amount) * float(ratio), -3)
        return vnd_amount

    def get_cc_ration(self, c1, c2):
        # return r: 1xc1 = rxc2 => r = c1/c2 = (USD/c2)/(USD/c1) = r2/r1
        # c1 = c1.upper()
        # c2 = c2.upper()
        # if c1 == 'RP':
        #     c1 = 'IDR'
        # if c2 == 'RP':
        #     c2 = 'IDR'
        c1 = currency_mapping(c1)
        c2 = currency_mapping(c2)
        _currency_ratio = currency_ratio()
        if (
                f"{c1}{c2}" not in _currency_ratio.get('quotes', {})
                and f"{c2}{c1}" not in _currency_ratio.get('quotes', {})
        ):
            logger.warning(f"Currency rate {c1}{c2} is not exist")
            return self.get_usd_ratio(c2)/self.get_usd_ratio(c1)
        if f"{c1}{c2}" in _currency_ratio.get('quotes', {}):
            return float(_currency_ratio['quotes'][f"{c1}{c2}"])
        if f"{c2}{c1}" in _currency_ratio.get('quotes', {}):
            return 1/float(_currency_ratio['quotes'][f"{c2}{c1}"])

    def get_usd_ratio(self, currency='usd'):
        currency = currency_mapping(currency)
        _currency_ratio = currency_ratio()
        if (
                not _currency_ratio.get('success')
                or f"USD{currency}" not in _currency_ratio.get('quotes', {})
        ):
            logger.warning(f"Currency rate {currency} is not exist")
            if currency == 'VND':
                return 23250
            elif currency == 'THB':
                return 30.26
            elif currency == 'TWD':
                return 31.48
            elif currency == 'HKD':
                return 7.8
            elif currency == 'JPY':
                return 105.53
            elif currency == 'BRL':
                return 5.33
            elif currency == 'USD':
                return 1
            else:
                raise ValueError(f'Currency rate USD{currency} is not exist')

        resp_currency = float(_currency_ratio['quotes'][f"USD{currency}"])
        # logger.info(f'using rate USD{currency} at {resp_currency}')
        return resp_currency

    def convert_currency(self, amount, ratio, decimal=2):
        return round(float(amount) / float(ratio), decimal)


def update_data():
    _currency_ratio = get_file(settings.CURRENCY_FILE, settings.ELSA_CONFIG_BUCKET, settings.CURRENCY_RATIO)
    if _currency_ratio and _currency_ratio.get('quotes'):
        mem_cache.hmset('currency_ratio_quotes', _currency_ratio['quotes'])
    update_price_data()


def price():
    global price_cache_last_time
    global price_data
    _price_cache_last_time = mem_cache.get('price_cache_last_time')
    # print('_cache_object_time', _price_cache_last_time)
    # print('price_cache_last_time', price_cache_last_time)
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
            if type(obj[key]) == list:
                obj[key].clear()
                obj[key].extend(data[key])
            elif type(obj[key]) == dict:
                obj[key].clear()
                obj[key].update(data[key])
            else:
                obj[key] = data[key]
        else:
            obj[key] = data[key]


def update_usd_to_price_data(obj):
    converter = Converter()
    all_discount_plan = obj['ALL_DISCOUNT_PLAN']
    for code in obj['ALL_DISCOUNT_PLAN']:
        _currency = all_discount_plan[code]['currency']
        usd = {}
        base_usd = {}
        discount_prices = all_discount_plan[code].get('discount_prices', {})
        base_prices = all_discount_plan[code].get('base_prices', {})
        for key in discount_prices:
            usd[key] = converter.convert_to_usd(discount_prices[key], _currency)
            base_usd[key] = converter.convert_to_usd(base_prices[key], _currency)
        all_discount_plan[code].update({
            'usd': usd,
            'base_usd': base_usd,
        })
        if _currency not in settings.PAYPAL_SUPPORT_CURRENCIES:
            all_discount_plan[code].update({
                'usd_require': 'yes'
            })


def update_usd_to_product_data(obj):
    converter = Converter()
    _currency = obj['currency']
    usd = {}
    base_usd = {}
    _discount_prices = obj['discount_prices']
    _base_prices = obj['base_prices']
    for key in _discount_prices:
        usd[key] = converter.convert_to_usd(_discount_prices[key], _currency)
        base_usd[key] = converter.convert_to_usd(_base_prices[key], _currency)
    obj.update({
        'usd': usd,
        'base_usd': base_usd,
    })
    if _currency not in settings.PAYPAL_SUPPORT_CURRENCIES:
        obj.update({
            'usd_require': 'yes'
        })
    return obj


def update_price_data():
    global price_cache_last_time
    global price_data

    _price_data = get_file(settings.PRICE_FILE, settings.ELSA_CONFIG_BUCKET, settings.PRICE_S3_KEY)
    if _price_data:
        update_usd_to_price_data(_price_data)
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
        if s3:
            s3.download_file(bucket, key, filename)
    except:
        logger.exception(f'download file {filename} from S3 failed. Trying to get the file in the server.')
    with open(filename, 'r') as data:
        try:
            return json.load(data)
        except:
            logger.exception('s3 config bad json')
            return {}

def get_file_from_cloudfront(s3_key, filename):
    try:
        response = urlopen(f"{settings.ELSA_CONFIG_CDN}/{s3_key}")
        return json.loads(response.read())
    except Exception as e:
        logger.exception(str(e))
        if filename is not None:
            with open(filename, 'r') as data:
                try:
                    return json.load(data)
                except:
                    logger.exception('Can not get file or file is not exist')
                    return {}
        return {}

def upload_to_s3(bucket_name, object_key, data):
    try:
        response = s3.put_object(Body=data, Bucket=bucket_name, Key=object_key)
        return True
    except Exception:
        logger.exception(f"upload_to_s3")
        return False


try:
    if settings.ENVIRON in ['DEV', 'PROD', 'STG'] and not os.getenv('IS_GITLAB_CI'):
        update_data()
        # update_price_data()
except:  # avoid error in ci
    raise

if __name__ == "__main__":
    print(get_file('ratio.json', 'elsa-config', 'catalog/ratio.json'))
