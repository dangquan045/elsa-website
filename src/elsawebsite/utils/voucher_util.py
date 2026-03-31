import datetime
import hashlib
import hmac
import json
import logging
import re
import time
from decimal import Decimal
import boto3
import requests
from boto3.dynamodb.conditions import Key
from django.conf import settings
from helper import profile as pf
from api.models import Voucher
from elsawebsite.utils.notification import backend_notification
from elsawebsite.utils.s3 import price_data


OXFORD_PACKAGES = [
    "oxford_starter",
    "oxford_elementary",
    "oxford_pre_intermediate",
    "oxford_intermediate",
    "oxford_upper_intermediate",
    "oxford_advanced",
    "oxford_all_books"
]

OXFORD_BOOKS = {
    '1': 'Oxford Starter',
    '2': 'Oxford Elementary',
    '3': 'Oxford Pre-Intermediate',
    '4': 'Oxford Intermediate',
    '5': 'Oxford Upper-Intermediate',
    '6': 'Oxford Advanced',
    'ALL': 'Oxford All Books'
}

OXFORD_PACKAGES_PREFIXES = {
    "oxford_starter": {
        "MKT": "TELVIOXFORD1",
        "BD": "BDOXFORD1",
    },
    "oxford_elementary": {
        "MKT": "TELVIOXFORD2",
        "BD": "BDOXFORD2",
    },
    "oxford_pre_intermediate": {
        "MKT": "TELVIOXFORD3",
        "BD": "BDOXFORD3",
    },
    "oxford_intermediate": {
        "MKT": "TELVIOXFORD4",
        "BD": "BDOXFORD4",
    },
    "oxford_upper_intermediate": {
        "MKT": "TELVIOXFORD5",
        "BD": "BDOXFORD5",
    },
    "oxford_advanced": {
        "MKT": "TELVIOXFORD6",
        "BD": "BDOXFORD6",
    },
    "oxford_all_books": {
        "MKT": "TELVIOXFORDALL",
        "BD": "BDOXFORDALL",
    },
}

logger = logging.getLogger(__name__)


def get_product_type_mapping():
    _ = price_data.get('PACKAGES_PRODUCT_MAPPINGS', [])
    return {item['package']: item for item in _}


def product_type_to_voucher_type(product_type):
    voucher_type = product_type
    if product_type == 'ELSA_SPEAK' or product_type == 'BUNDLE_ELSA_PRE_PRO':
        voucher_type = '1'
    return voucher_type


def get_reserved_voucher(prefix, credit, price, quantity, product_type='ELSA_SPEAK'):
    vouchers = []
    try:
        voucher_type = product_type_to_voucher_type(product_type)
        rows = Voucher.get(prefix, credit, price, voucher_type=voucher_type)
        available = rows.count()
        max_provide = min(available, int(quantity))
        if max_provide > 0:
            for i in range(max_provide):
                _ = rows[i]
                _.flag = True
                _.save()
                vouchers.append(_.voucher)
    except:
        logger.exception('get_reserved_voucher')
        pass
    logger.warning(f'get reserved vouchers {vouchers}')
    return vouchers


@pf.run_async_in_thread
def save_reserved_voucher(membership, quantity, discount_percent, discount_code, amt, reserve_amount=20,
                          prevent_multiple_free=False, product_type='ELSA_SPEAK', site_code=''):
    try:
        voucher_type = product_type_to_voucher_type(product_type)
        rows_count = Voucher.get(discount_code, membership, amt, voucher_type).count()
        # if amt == 0:
        #     reserve_amount = 50
        if rows_count < reserve_amount:
            code = get_voucher_new(membership, 1, discount_percent, discount_code, amt,
                                   prevent_multiple_free=prevent_multiple_free, product_type=product_type, site_code=site_code)

            return Voucher.new(voucher_type, code[0], membership, discount_code, amt)  # auto duplicate
    except:
        logger.exception('save_reserved_voucher')
        return None


def get_voucher_json(membership, quantity, discount_percent, discount_code, amt, expire_at='30180914', is_new=False):
    voucher_json = {
        "name": "automated_voucher",
        "type": "subscription",
        "value": str(membership),
        "quantity": int(quantity),
        "expire_at": expire_at,
        "number_of_uses": 1,
        "allow_multiple": True,
        "discount": str(discount_percent),
        "prefix": str(discount_code).replace(" ", "_"),
        "price": float(amt),
        "is_new": is_new,
    }
    return voucher_json


def get_dynamodb_table():
    dynamodb = boto3.resource(
        'dynamodb',
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        region_name=settings.REGION_NAME
    )
    return dynamodb.Table(settings.TABLE_NAME)


def check_voucher_created(tx):
    table = get_dynamodb_table()
    response = table.query(
        KeyConditionExpression=Key('Transaction_ID').eq(tx)
    )
    if response['Count'] == 0:
        return False
    return True


def wait_for_voucher(tx):
    count = 0
    while True:
        try:
            voucher_created = check_voucher_created(tx)
        except:
            voucher_created = False
        if voucher_created:
            break
        else:
            count += 1
            if count > 30:
                raise ValueError('Timeout')
            time.sleep(1)


def wait_for_voucher_info(tx):
    count = 0
    while True:
        try:
            voucher_info = get_voucher_info(tx)
        except:
            voucher_info = {}
        if voucher_info:
            return voucher_info
        else:
            count += 1
            if count > 30:
                raise ValueError('Timeout')
            time.sleep(1)


def post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, discount_code, membership, package_dict={}):
    table = get_dynamodb_table()
    now = datetime.datetime.now()
    formatted_date = now.strftime("%Y-%m-%d %H:%M")
    item = {
        'Transaction_ID': tx,
        'membership_type': membership,
        'discount_code': discount_code,
        'voucher': ', '.join(voucher_list),
        'discount_percent': str(discount_percent),
        'date': formatted_date
    }
    if package_dict:
        item['package_dict'] = package_dict
    item = json.loads(json.dumps(item), parse_float=Decimal)
    # for voucher in voucher_list:
    table.put_item(
        Item=item
    )


def get_voucher_list(tx):
    voucher_list = []
    table = get_dynamodb_table()
    response = table.query(
        KeyConditionExpression=Key('Transaction_ID').eq(tx)
    )
    # for i in range(0, response['Count']):
    #     voucher_list.append(response['Items'][0]['voucher'])
    # return voucher_list
    if len(response['Items']) > 0:
        return response['Items'][0]['voucher'].split(', ')


def get_voucher_info(tx):
    table = get_dynamodb_table()
    response = table.query(
        KeyConditionExpression=Key('Transaction_ID').eq(tx)
    )
    for item in response['Items']:
        return item
    return {}


# def get_voucher_dict(tx):
#     # include bogo voucher -> membership_type has no longer meaning -> this fucntion only works for simplest cases
#     # it also does not work for multiple memberships: e.g. 1 x one_year_credit and 1 x oxford_starter
#     voucher_dict = {}
#     table = get_dynamodb_table()
#     response = table.query(
#         KeyConditionExpression=Key('Transaction_ID').eq(tx)
#     )
#     print(response['Items'], response['Count'])
#     for item in response['Items']:
#         key = item['membership_type']
#         if key in voucher_dict:
#             voucher_dict[key].extend(item['voucher'].split(', '))
#         else:
#             voucher_dict[key] = item['voucher'].split(', ')
#     return voucher_dict


def get_session_token():
    LOGIN_URL = settings.VOUCHER_LOGIN_URL
    TOKEN = settings.PRODUCTION_TOKEN
    headers = {"x-access-token": TOKEN}
    body = {"email": settings.EMAIL_HOST_USER, "password": settings.EMAIL_HOST_PASSWORD}
    response = requests.post(LOGIN_URL, headers=headers, json=body, verify=False)
    if response.status_code == 200:
        session_token = json.loads(response.text)['session']
        return session_token


# def get_voucher(session_token, voucher_json):
#     if settings.ENVIRON == 'PROD':
#         voucher_url = settings.VOUCHER_CREATION_URL
#         token = settings.PRODUCTION_TOKEN
#         headers = {"x-access-token": token, "x-session-token": session_token}
#         body = voucher_json
#
#         try:
#             response = requests.post(voucher_url, headers=headers, json=body, verify=False)
#             obj = json.loads(response.text)
#             return obj["vouchers"]
#         except:
#             raise Exception('[500] Internal Server Error. Please contact support@elsanow.io')
#     else:
#         return []


def get_voucher_new(membership, quantity, discount_percent, discount_code, amt, expire_at='30180914', is_new=False,
                    prevent_multiple_free=False, product_type='ELSA_SPEAK', site_code='', group_slot=1):
    payload = {
        "name": "automated_voucher",
        "type": "subscription",
        "group_slot": group_slot,
        "value": str(membership),
        "number_of_uses": 1,
        "allow_multiple": True,
        "expire_at": expire_at,
        "quantity": int(quantity),
        "ts": time.time(),
        "discount": str(discount_percent),
        "prefix": str(discount_code).replace(" ", "_")[:15],
        "price": float(amt)/int(quantity),
        "only_new_users": is_new,
        "product_type": product_type,
        "metadata": {
            "sale_channel": site_code,
            "site_code": site_code,
        }
    }
    if prevent_multiple_free:
        payload['prevent_multiple_free'] = True
    logger.info(f"[create_new_voucher() -- payload {payload}]")
    signature = hmac.new(settings.VOUCHER_SECRET_KEY.encode(),
                         json.dumps(payload).encode(), hashlib.sha256).hexdigest()
    url = settings.NEW_VOUCHER_CREATION_URL
    headers = {
        'Content-Type': 'application/json',
        'Accept-Charset': 'UTF-8',
        'Elsa-Access': settings.VOUCHER_ELSA_ACCESS,
        'Elsa-Signature': signature
    }
    response_text = ''
    status_code = ''
    try:
        response = requests.request("POST", url, headers=headers, json=payload)
        status_code = response.status_code
        response_text = response.text
        logger.info(f'get_voucher_new --url {url} --header {headers} --payload {payload} --response {response.text}')
        if 500 <= response.status_code < 600:  # 5xx
            backend_notification(url, response.status_code, message=response.text)
            logger.error(f'get_voucher_new --url {url} --header {headers} --payload {payload} --response {response.text}')
            raise Exception(f'[{response.status_code}] Internal Server Error')
        elif response.status_code == 400:
            logger.error(response_text)
            return None
        response_json = response.json()
        if "vouchers" not in response_json:
            logger.error(f'get_voucher_new --url {url} --header {headers} --payload {payload} --response {response.text}')
            raise Exception(f'[{response.status_code}] Internal Server Error')
        return response.json()["vouchers"]
    except:
        logger.exception(f'get_voucher_new {url} {headers} {payload} {status_code} {response_text}')
        raise Exception(f'Create voucher [{status_code}] {response_text}. Please contact support@elsanow.io with info '
                        f'{payload}')


# def gen_voucher_list_v0(membership, quantity, discount_percent, discount_code, amt, expire_at='30180914'):
#     voucher_json = get_voucher_json(
#         membership, quantity, discount_percent, discount_code, amt, expire_at=expire_at)
#     session_token = get_session_token()
#     voucher_list = get_voucher(session_token, voucher_json)
#     return {membership: voucher_list}


def prefix_convert(membership, discount_code):
    if membership in OXFORD_PACKAGES:
        if discount_code.startswith('BD'):
            discount_code = OXFORD_PACKAGES_PREFIXES[membership]['BD']
        else:
            discount_code = OXFORD_PACKAGES_PREFIXES[membership]['MKT']
        membership = 'lifetime_membership'
    return membership, discount_code


def product_code_convert(membership, product_type):
    packages_product_mappings = get_product_type_mapping()
    if product_type is None:
        if membership in packages_product_mappings:
            product_type = packages_product_mappings[membership]['product_type'].upper()
            duration = packages_product_mappings[membership]['duration']
            if duration and product_type:
                return duration, product_type
            else:
                product_type = 'BUNDLE_ELSA_PRE_PRO'
        else:
            product_type = 'BUNDLE_ELSA_PRE_PRO'
    return membership, product_type


def product_code_to_product_type(membership, product_type):
    membership, product_type = product_code_convert(membership, product_type)
    return product_type


def get_group_slot(membership):

    match = re.match(r'^x(\d+):(.+)$', membership)
    if match:
        return int(match.group(1))
    return 1


def gen_voucher_list(membership, quantity, discount_percent, discount_code, amt, expire_at='30180914', is_new=False,
                     prevent_multiple_free=False, product_type=None, site_code='',
                     mode_multiple_onetime=False, multiple_onetime_type=''):

    logger.info(f'FAMILY PLAN: gen_voucher_list')

    convert_membership, convert_discount_code = prefix_convert(membership, discount_code)
    convert_membership, convert_product_type = product_code_convert(membership, product_type)

    group_slot = 1
    if mode_multiple_onetime and multiple_onetime_type == 'group':
        # apply family plan
        group_slot = get_group_slot(membership)
        amt = 0

    logger.info(f'FAMILY PLAN: membership {membership}')
    logger.info(f'FAMILY PLAN: mode_multiple_onetime {mode_multiple_onetime}')
    logger.info(f'FAMILY PLAN: multiple_onetime_type {multiple_onetime_type}')
    logger.info(f'FAMILY PLAN: group_slot {group_slot}')

    try:
        save_reserved_voucher(convert_membership, quantity, discount_percent, convert_discount_code, amt,
                              prevent_multiple_free=prevent_multiple_free, product_type=convert_product_type, site_code=site_code)
        # Note: keep membership as the return key
        return {
            membership: get_voucher_new(convert_membership,
                                        quantity,
                                        discount_percent,
                                        convert_discount_code,
                                        amt,
                                        expire_at=expire_at,
                                        is_new=is_new,
                                        prevent_multiple_free=prevent_multiple_free,
                                        product_type=convert_product_type,
                                        site_code=site_code,
                                        group_slot=group_slot)
        }
    except Exception as e:
        logger.warning('Voucher service unavailable, try to get reserved vouchers')
        vouchers = get_reserved_voucher(convert_discount_code, convert_membership, amt, quantity)
        if vouchers:
            # Note: keep membership as the return key
            return {membership: vouchers}
        else:
            raise e
