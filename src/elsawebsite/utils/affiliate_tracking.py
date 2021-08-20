import json
import os
import logging
import time
from urllib import parse
import base64
import requests

from datetime import timedelta, datetime

from django.conf import settings
from django.utils import timezone
from api.models import AffiliateTracking, TrackingLeadSource
from elsawebsite.discount_plan import DiscountSecond, DiscountFirst
from elsawebsite.utils import zoho, email
from helper.profile import create_retry_decorator
from helper import profile as pf
logger = logging.getLogger(__name__)
ACCESSTRADE_KEY = os.getenv('ACCESSTRADE_KEY', '')
ADPIA_MERCHANT_ID = os.getenv('ADPIA_MERCHANT_ID', '')
ADPIA_MERCHANT_PASSWORD = os.getenv('ADPIA_MERCHANT_PASSWORD', '')


from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.ssl_ import create_urllib3_context

# This is the 2.11 Requests cipher string, containing 3DES.
CIPHERS = (
    'ALL:@SECLEVEL=1'
)


class DESAdapter(HTTPAdapter):
    """
    A TransportAdapter that re-enables 3DES support in Requests.
    """
    def init_poolmanager(self, *args, **kwargs):
        context = create_urllib3_context(ciphers=CIPHERS)
        kwargs['ssl_context'] = context
        return super(DESAdapter, self).init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, *args, **kwargs):
        context = create_urllib3_context(ciphers=CIPHERS)
        kwargs['ssl_context'] = context
        return super(DESAdapter, self).proxy_manager_for(*args, **kwargs)


def last_exception_handler(func_name, except_str, *args, **kwargs):
    logger.warning('Affiliate tracking exception, saving the case to database')
    AffiliateTracking.new(function=func_name, args_dumped=json.dumps(args), kwarg_dumped=json.dumps(kwargs), reason=except_str[:100])


class AffiliateException(ValueError):
    pass


def cond(e, times):
    if times >= 3:
        return False
    if not isinstance(e, AffiliateException):
        return False
    logger.warning('Exception on Affiliate, retrying')
    return True


_retry = create_retry_decorator(cond, waiting_time=5, raise_ex=True, last_exception_handler=last_exception_handler)


# @pf.run_async_in_thread
@_retry
def accesstrade_order(web_tracking_lead_source, record_id, payment_info, method='COD', close='won'):
    package = payment_info.get('membership')
    try:
        if method != 'COD':
            transaction_id = f'{record_id}_{round(time.time())}'
        else:
            transaction_id = record_id
        _aff_sid = ''
        _ = TrackingLeadSource.get_tracking(record_id)
        data = _.data
        if data:
            _aff_sid = data.get('query_dict', {}).get('aff_sid')
            if not _aff_sid:
                _aff_sid = data.get('cookie', {}).get('_aff_sid')
        price = payment_info.get('price')
        discount = payment_info.get('discount')
        phone = payment_info.get('phone')
        transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        accesstrade_create_order_api(transaction_id, package, _aff_sid, price, discount, phone,
                                     transaction_time=transaction_time)
        return accesstrade_close_order_api(transaction_id, package, close=close)
    except:
        logger.exception('accesstrade_order')
        raise


@_retry
def accesstrade_order_cod_close_lost(web_tracking_lead_source, lead_id, membership=''):
    transaction_id = lead_id
    package = membership
    # _ = TrackingLeadSource.get_tracking(lead_id)
    # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return accesstrade_close_order_api(transaction_id, package, close='lost')


@pf.run_async_in_thread
@_retry
def accesstrade_create_order(web_tracking_lead_source, record_id, method='COD', cookie={}):
    """
    for COD only
    :param web_tracking_lead_source:
    :param record_id:
    :param method:
    :param cookie:
    :return:
    """
    lead_info = zoho.get_lead_by_lead_id(record_id)
    if lead_info:
        try:
            json_data = json.loads(lead_info)["data"][0]
            package = zoho.package_sold_to_membership(json_data['Package'])
            if not package:
                package = 'lifetime_membership'
            phone = json_data['Phone']
            second_discount_code = json_data['Discount_Code']
            price = json_data['Amount']
            discount_code = json_data['Discount_Code_Selling_Price']
        except Exception:
            logger.exception('accesstrade_create_order')
            raise
    else:
        raise AffiliateException(f'no lead info {record_id}')

    # discount_first = DiscountFirst(discount_code, 'vnd')
    # discount = discount_first.re_calulate_discount(price, package)
    if not second_discount_code or second_discount_code == 'None':
        discount = 0
    else:
        # discount_code = 'INFACCESSTRADE'
        discount_first = DiscountFirst(discount_code, 'vnd')
        discount_price, list_price = discount_first.get_price_info(None, package)
        discount = round((discount_price - price)/discount_price)
    _aff_sid = cookie.get('_aff_sid', '')
    _ = TrackingLeadSource.get_tracking(record_id)
    if not _aff_sid:
        data = _.data
        if data:
            _aff_sid = data.get('query_dict', {}).get('aff_sid')
            if not _aff_sid:
                _aff_sid = data.get('cookie', {}).get('_aff_sid')
    transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return accesstrade_create_order_api(record_id, package, _aff_sid, price, discount, phone,
                                        transaction_time=transaction_time)


def accesstrade_create_order_api(record_id, package, _aff_sid, price, discount, phone, transaction_time=''):
    if not transaction_time:
        transaction_time = (timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    body = {
      "conversion_id": record_id,
      "conversion_result_id": "30",
      "tracking_id": _aff_sid,
      "transaction_id": record_id,
      "transaction_time": transaction_time,
      "transaction_value": price,
      "transaction_discount": discount,
      "extra":
        {
          "phone_number": phone
        }
      ,
      "items": [
        {
          "id": package,
          "sku": package,
          "name": package,
          "price": price,
          "quantity": 1,
          "category": package,
          "category_id": package
        }
      ]
    }
    access_key = ACCESSTRADE_KEY
    res = requests.post('https://api.accesstrade.vn/v1/postbacks/conversions', json=body,
                        headers={
                            'Authorization': f'Token {access_key}',
                            'Content-Type': 'application/json'
                        })
    logger.info(f'accesstrade api {body} {res.text} {res.status_code}')
    if res.status_code != 200:
        raise AffiliateException(f'status_code: {res.status_code}')


def accesstrade_close_order_api(transaction_id, package, close='won'):
    if close == 'won':
        body = {
          "transaction_id": transaction_id,
          "status": 1,
          "items": [
            {
              "id": package,
              "status": 1
            }
          ]
        }
    else:
        body = {
            "transaction_id": transaction_id,
            "status": 2,
            "rejected_reason": "cancelled by customer",
            "items": [
                {
                    "id": package,
                    "status": 2,
                    "extra":
                        {
                            "rejected_reason": "cancelled by customer"
                        }
                },
            ]
        }
    access_key = ACCESSTRADE_KEY
    res = requests.put('https://api.accesstrade.vn/v1/postbacks/conversions', json=body,
                        headers={
                            'Authorization': f'Token {access_key}',
                            'Content-Type': 'application/json'
                        })
    logger.info(f'accesstrade api {body} {res.text} {res.status_code}')
    if res.status_code == 200:
        return
    else:
        raise AffiliateException(f'status_code: {res.status_code}')


class Affiliate:
    @staticmethod
    def accesstrade_create_order(web_tracking_lead_source, record_id, method="COD", cookie={}):
        """
        create an order
        :param web_tracking_lead_source:
        :param record_id:
        :param method:
        :param cookie:
        :return:
        """
        logger.info('accesstrade_create_order')
        accesstrade_create_order(web_tracking_lead_source, record_id, method=method, cookie=cookie)

    @staticmethod
    def accesstrade_order(web_tracking_lead_source, record_id, payment_info, method='COD', close='won'):
        """
        create an order and close won it
        :param web_tracking_lead_source:
        :param record_id:
        :param payment_info:
        :param method:
        :param close:
        :return:
        """
        logger.info('accesstrade_order')
        accesstrade_order(web_tracking_lead_source, record_id, payment_info, method=method, close=close)

    @staticmethod
    def accesstrade_order_cod_close_lost(web_tracking_lead_source, lead_id, membership=''):
        """
        close lost an order
        :param web_tracking_lead_source:
        :param lead_id:
        :param membership:
        :return:
        """
        logger.info('accesstrade_order_cod_close_lost')
        accesstrade_order_cod_close_lost(web_tracking_lead_source, lead_id, membership=membership)

    @staticmethod
    def adpia_create_order(web_tracking_lead_source, record_id, method="COD", cookie={}):
        print('adpia_create_order')
        adpia_create_order(web_tracking_lead_source, record_id, method=method, cookie=cookie)

    @staticmethod
    def adpia_order(web_tracking_lead_source, record_id, payment_info, method='COD', close='won'):
        logger.info('adpia_order')
        adpia_order(web_tracking_lead_source, record_id, payment_info, method=method, close=close)

    @staticmethod
    def adpia_order_cod_close_lost(web_tracking_lead_source, lead_id, membership='', price=0, reason=""):
        logger.info('adpia_order_cod_close_lost')
        adpia_order_cod_close_lost(web_tracking_lead_source, lead_id, membership=membership, price=price, reason=reason)


@_retry
def adpia_order(web_tracking_lead_source, record_id, payment_info, method='COD', close='won'):
    package = payment_info.get('membership')
    try:
        if method != 'COD':
            transaction_id = f'{record_id}_{round(time.time())}'
        else:
            transaction_id = record_id
        click_id = ''
        _ = TrackingLeadSource.get_tracking(record_id)
        data = _.data
        if data:
            click_id = data.get('query_dict', {}).get('clickid')
            if not click_id:
                click_id = data.get('cookie', {}).get('APINFO')
        price = payment_info.get('price')
        discount = payment_info.get('discount')
        phone = payment_info.get('phone')
        transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        adpia_create_order_api(transaction_id, package, click_id, price, discount, phone,
                                     transaction_time=transaction_time)
        return adpia_close_order_api(transaction_id, price, close=close, product_code=package)
    except:
        logger.exception('accesstrade_order')
        raise

@_retry
def adpia_order_cod_close_lost(web_tracking_lead_source, lead_id, membership='', price=0, reason=""):
    transaction_id = lead_id
    package = membership
    # _ = TrackingLeadSource.get_tracking(lead_id)
    # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return adpia_close_order_api(transaction_id, price, close='lost', reason=reason, product_code=membership)


@pf.run_async_in_thread
@_retry
def adpia_create_order(web_tracking_lead_source, record_id, method='COD', cookie={}):
    """
    for COD only
    :param web_tracking_lead_source:
    :param record_id:
    :param method:
    :param cookie:
    :return:
    """
    lead_info = zoho.get_lead_by_lead_id(record_id)
    if lead_info:
        try:
            json_data = json.loads(lead_info)["data"][0]
            package = zoho.package_sold_to_membership(json_data['Package'])
            if not package:
                package = 'lifetime_membership'
            phone = json_data['Phone']
            name = json_data['Full_Name']
            second_discount_code = json_data['Discount_Code']
            discount_code = json_data['Discount_Code_Selling_Price']
            price = json_data['Amount']
        except Exception:
            logger.exception('accesstrade_create_order')
            raise
    else:
        raise AffiliateException(f'no lead info {record_id}')

    # discount_first = DiscountFirst(discount_code, 'vnd')
    # discount = discount_first.re_calulate_discount(price, package)
    if not second_discount_code or second_discount_code == 'None':
        discount = 0
    else:
        discount_code = discount_code or web_tracking_lead_source
        discount_first = DiscountFirst(discount_code, 'vnd')
        discount_price, list_price = discount_first.get_price_info(None, package)
        discount = round((discount_price - price)/discount_price)
    click_id = cookie.get('APINFO', '')
    _ = TrackingLeadSource.get_tracking(record_id)
    if not click_id:
        data = _.data
        if data:
            click_id = data.get('query_dict', {}).get('clickid')
            if not click_id:
                click_id = data.get('cookie', {}).get('APINFO')
    transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return adpia_create_order_api(record_id, package, click_id, price, discount, name,
                                        transaction_time=transaction_time)


def adpia_create_order_api(transaction_id, package, click_id, price, discount, name, transaction_time=''):
    if not transaction_time:
        transaction_time = (timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    body = {
      "order_code": transaction_id,  # -- Mã đơn hàng
      "order_time": transaction_time,
      "order_value": price,
      "clickid": click_id,
      "customer": name,
      "product_code": package,
    }
    token = base64.b64encode(f'{ADPIA_MERCHANT_ID}: {ADPIA_MERCHANT_PASSWORD}'.encode('ascii')).decode('ascii')
    s = requests.Session()
    s.mount('https://api.adpia.vn', DESAdapter())
    res = s.post('https://api.adpia.vn/merchant/postback/elsa', json=body,
                        headers={
                            'Authorization': f'Authorization {token}',
                            'Content-Type': 'application/json'
                        })
    logger.info(f'adpia api {body} {res.text} {res.status_code}')
    if res.status_code != 200:
        email.send_mail_async(settings.ADMIN_MAILS, 'adpia',
                              f'adpia api {body} {res.text} {res.status_code}')
        raise AffiliateException(f'status_code: {res.status_code}')


def adpia_close_order_api(transaction_id, price, close='won', reason='', product_code=''):
    if close == 'won':
        body = {
            "order_code": transaction_id,  # -- Mã đơn hàng
            "order_value": price,
            "order_status": "approved",
            "reject_reason": reason,
            "product_code": product_code,
        }
    else:
        body = {
            "order_code": transaction_id,  # -- Mã đơn hàng
            "order_value": price,
            "order_status": "rejected",
            "reject_reason": reason or "cancelled by customer",
            "product_code": product_code,
        }

    token = base64.b64encode(f'{ADPIA_MERCHANT_ID}: {ADPIA_MERCHANT_PASSWORD}')
    s = requests.Session()
    s.mount('https://api.adpia.vn', DESAdapter())
    res = s.post('https://api.adpia.vn/merchant/postback/elsa', json=body,
                        headers={
                            'Authorization': f'Authorization {token}',
                            'Content-Type': 'application/json'
                        })
    logger.info(f'adpia api {body} {res.text} {res.status_code}')
    if res.status_code != 200:
        email.send_mail_async(settings.ADMIN_MAILS, 'adpia',
                              f'adpia api {body} {res.text} {res.status_code}')
        raise AffiliateException(f'status_code: {res.status_code}')
