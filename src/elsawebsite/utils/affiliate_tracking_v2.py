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
        price = payment_info.get('price')
        discount = payment_info.get('discount')
        phone = payment_info.get('phone')
        _aff_sid = AccessTradeAPI.get_clickid(record_id)
        # _ = TrackingLeadSource.get_tracking(record_id)
        # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        AccessTradeAPI.create_order_api(transaction_id, package, _aff_sid, price, discount, phone)
        return AccessTradeAPI.close_order_api(transaction_id, package, close=close)
    except:
        logger.exception('accesstrade_order')
        raise


@_retry
def accesstrade_order_cod_close_lost(web_tracking_lead_source, lead_id, membership=''):
    transaction_id = lead_id
    package = membership
    # _ = TrackingLeadSource.get_tracking(lead_id)
    # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return AccessTradeAPI.close_order_api(transaction_id, package, close='lost')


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
            package = zoho.get_membership(json_data)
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
    _aff_sid = AccessTradeAPI.get_clickid(record_id, cookie=cookie)
    # _ = TrackingLeadSource.get_tracking(record_id)
    # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return AccessTradeAPI.create_order_api(record_id, package, _aff_sid, price, discount, phone)


class AccessTradeAPI:
    headers = {
        'Authorization': f'Token {ACCESSTRADE_KEY}',
        'Content-Type': 'application/json'
    }
    url = 'https://api.accesstrade.vn/v1/postbacks/conversions'
    class_name = 'AccessTrade'
    lower_security = False
    domain = 'https://api.accesstrade.vn'
    create_method = 'post'
    close_method = 'put'
    query_key = 'aff_sid'  # query param appear on landing page url, eg. ?aff_sid=
    cookie_key = '_aff_sid'  # cookie key that affiliate script use to save aff_sid

    @classmethod
    def _prepare_new_body(cls, record_id, package, _aff_sid, price, discount, phone, transaction_time=''):
        if not transaction_time:
            transaction_time = (timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        return {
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

    @classmethod
    def create_order_api(cls, *args, **kwargs):
        body = cls._prepare_new_body(*args, **kwargs)
        cls._call_api(body, method=cls.create_method)

    @classmethod
    def _prepare_close_body(cls, transaction_id, package, close='won'):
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
        return body

    @classmethod
    def close_order_api(cls, *args, **kwargs):
        body = cls._prepare_new_body(*args, **kwargs)
        cls._call_api(body, method=cls.close_method)

    @classmethod
    def _call_api(cls, body, method='get'):
        with requests.Session() as s:
            if cls.lower_security:
                s.mount(cls.domain, DESAdapter())
            if method != 'get':
                res = s.request(method, cls.url, json=body, headers=cls.headers)
            else:
                res = s.get(cls.url, params=body, headers=cls.headers)
            logger.info(f'{cls.class_name} api {body} {res.text} {res.status_code}')
            if res.status_code != 200:
                email.send_mail_async(settings.ADMIN_MAILS, cls.class_name,
                                      f'{cls.class_name} api {body} {res.text} {res.status_code}', bcc_to_admins=False)
                raise AffiliateException(f'status_code: {res.status_code}')

    @classmethod
    def get_clickid(cls, record_id, cookie: dict = None):
        return _get_click_id(record_id, cookie, query_key=cls.query_key, cookie_key=cls.cookie_key)


def _get_click_id(record_id, cookie, query_key='click_id', cookie_key='click_id'):
    click_id = ''
    if cookie:
        click_id = cookie.get(cookie_key, '')
    if not click_id:
        _ = TrackingLeadSource.get_tracking(record_id)
        data = _.data
        if data:
            click_id = data.get('query_dict', {}).get(query_key, '')
            if not click_id:
                click_id = data.get('cookie', {}).get(cookie_key, '')
    return click_id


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
        # logger.info('accesstrade_create_order')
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
        # logger.info('accesstrade_order')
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
        # logger.info('accesstrade_order_cod_close_lost')
        accesstrade_order_cod_close_lost(web_tracking_lead_source, lead_id, membership=membership)

    @staticmethod
    def adpia_create_order(web_tracking_lead_source, record_id, method="COD", cookie={}):
        # logger.info('adpia_create_order')
        adpia_create_order(web_tracking_lead_source, record_id, method=method, cookie=cookie)

    @staticmethod
    def adpia_order(web_tracking_lead_source, record_id, payment_info, method='COD', close='won'):
        # logger.info('adpia_order')
        adpia_order(web_tracking_lead_source, record_id, payment_info, method=method, close=close)

    @staticmethod
    def adpia_order_cod_close_lost(web_tracking_lead_source, lead_id, membership='', price=0, reason=""):
        # logger.info('adpia_order_cod_close_lost')
        adpia_order_cod_close_lost(web_tracking_lead_source, lead_id, membership=membership, price=price, reason=reason)

    @staticmethod
    def dinos_create_order(web_tracking_lead_source, record_id, method="COD", cookie={}):
        # logger.info('dinos_create_order')
        dinos_create_order(web_tracking_lead_source, record_id, method=method, cookie=cookie)

    @staticmethod
    def dinos_order(web_tracking_lead_source, record_id, payment_info, method='COD', close='won'):
        # logger.info('dinos_order')
        dinos_order(web_tracking_lead_source, record_id, payment_info, method=method, close=close)

    @staticmethod
    def dinos_order_cod_close_lost(web_tracking_lead_source, lead_id, membership='', price=0, reason=""):
        logger.info('dinos_order_cod_close_lost')
        dinos_order_cod_close_lost(web_tracking_lead_source, lead_id, membership=membership, price=price, reason=reason)


@_retry
def adpia_order(web_tracking_lead_source, record_id, payment_info, method='COD', close='won'):
    package = payment_info.get('membership')
    try:
        if method != 'COD':
            transaction_id = f'{record_id}_{round(time.time())}'
        else:
            transaction_id = record_id
        click_id = AdpiaAPI.get_clickid(record_id)
        price = payment_info.get('price')
        discount = payment_info.get('discount')
        phone = payment_info.get('phone')
        # _ = TrackingLeadSource.get_tracking(record_id)
        # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        AdpiaAPI.create_order_api(transaction_id, package, click_id, price, discount, phone)
        return AdpiaAPI.close_order_api(transaction_id, price, close=close, product_code=package)
    except:
        logger.exception('accesstrade_order')
        raise

@_retry
def adpia_order_cod_close_lost(web_tracking_lead_source, lead_id, membership='', price=0, reason=""):
    transaction_id = lead_id
    package = membership
    # _ = TrackingLeadSource.get_tracking(lead_id)
    # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return AdpiaAPI.close_order_api(transaction_id, price, close='lost', reason=reason, product_code=membership)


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
            package = zoho.get_membership(json_data)
            if not package:
                package = 'lifetime_membership'
            phone = json_data['Phone']
            name = json_data['Full_Name']
            second_discount_code = json_data['Discount_Code']
            discount_code = json_data['Discount_Code_Selling_Price']
            price = json_data['Amount']
        except Exception:
            logger.exception('adpia_create_order')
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
    click_id = AdpiaAPI.get_clickid(record_id, cookie=cookie)
    # _ = TrackingLeadSource.get_tracking(record_id)
    # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return AdpiaAPI.create_order_api(record_id, package, click_id, price, discount, name)


class AdpiaAPI(AccessTradeAPI):
    headers = {
         'Authorization': f'Authorization {base64.b64encode(f"{ADPIA_MERCHANT_ID}: {ADPIA_MERCHANT_PASSWORD}")}',
         'Content-Type': 'application/json'
    }
    url = 'https://api.adpia.vn/merchant/postback/elsa'
    class_name = 'Adpia'
    lower_security = True
    domain = 'https://api.adpia.vn'
    create_method = 'post'
    close_method = 'post'
    query_key = 'clickid'  # query param appear on landing page url, eg. ?clickid=
    cookie_key = 'APINFO'  # cookie key that affiliate script use to save clickid

    @classmethod
    def _prepare_new_body(cls, transaction_id, package, click_id, price, discount, phone, transaction_time=''):
        if not transaction_time:
            transaction_time = (timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        return {
          "order_code": transaction_id,  # -- Mã đơn hàng
          "order_time": transaction_time,
          "order_value": price,
          "clickid": click_id,
          "customer": phone,
          "product_code": package,
        }

    @classmethod
    def _prepare_close_body(cls, transaction_id, price, close='won', reason='', product_code=''):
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
        return body


@_retry
def dinos_order(web_tracking_lead_source, record_id, payment_info, method='COD', close='won'):
    package = payment_info.get('membership')
    try:
        if method != 'COD':
            transaction_id = f'{record_id}_{round(time.time())}'
        else:
            transaction_id = record_id
        price = payment_info.get('price')
        discount = payment_info.get('discount')
        phone = payment_info.get('phone')
        click_id = DinosAPI.get_clickid(record_id)
        # _ = TrackingLeadSource.get_tracking(record_id)
        # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        DinosAPI.create_order_api(transaction_id, package, click_id, price, discount, phone)
        return DinosAPI.close_order_api(transaction_id, price, close=close, product_code=package, click_id=click_id)
    except:
        logger.exception('accesstrade_order')
        raise

@_retry
def dinos_order_cod_close_lost(web_tracking_lead_source, lead_id, membership='', price=0, reason=""):
    transaction_id = lead_id
    # _ = TrackingLeadSource.get_tracking(lead_id)
    # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return DinosAPI.close_order_api(transaction_id, price, close='lost', reason=reason, product_code=membership)


@pf.run_async_in_thread
@_retry
def dinos_create_order(web_tracking_lead_source, record_id, method='COD', cookie={}):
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
            package = zoho.get_membership(json_data)
            if not package:
                package = 'lifetime_membership'
            phone = json_data['Phone']
            name = json_data['Full_Name']
            second_discount_code = json_data['Discount_Code']
            discount_code = json_data['Discount_Code_Selling_Price']
            price = json_data['Amount']
        except Exception:
            logger.exception('dinos_create_order')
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
    click_id = DinosAPI.get_clickid(record_id, cookie=cookie)
    # transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return DinosAPI.create_order_api(record_id, package, click_id, price, discount, name)


class DinosAPI(AccessTradeAPI):
    headers = {
        'Authorization': f'Authorization {base64.b64encode(f"{ADPIA_MERCHANT_ID}: {ADPIA_MERCHANT_PASSWORD}")}',
        'Content-Type': 'application/json'
    }
    url = 'https://api.dinos.vn/api/v1/post_back_campaign_redirect'
    class_name = 'Dinos'
    lower_security = True
    domain = 'https://api.dinos.vn'
    create_method = 'get'
    close_method = 'get'
    query_key = 'click_id'  # query param appear on landing page url, eg. ?click_id=
    cookie_key = 'PARTNER_CLICKID'  # cookie key that affiliate script use to save click_id

    @classmethod
    def _prepare_new_body(cls, transaction_id, package, click_id, price, discount, phone, transaction_time=''):
        # if not transaction_time:
        #     transaction_time = (timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        return {
            "transaction_id": transaction_id,  # -- Mã đơn hàng
            # "order_time": transaction_time,
            # "order_value": price,
            "status": "pending",  # {pending / approved / reject},
            "click_id": click_id,
            # "customer": name,
            "prd_code": package,
        }

    @classmethod
    def _prepare_close_body(cls, transaction_id, price, close='won', reason='', product_code='', click_id=''):
        if close == 'won':
            body = {
                "transaction_id": transaction_id,  # -- Mã đơn hàng
                # "order_value": price,
                "status": "approved",  # {pending / approved / reject},
                "click_id": click_id,
                # "reject_reason": reason,
                "prd_code": product_code,
            }
        else:
            body = {
                "transaction_id": transaction_id,  # -- Mã đơn hàng
                # "order_value": price,
                # "order_status": "rejected",
                "status": "reject",  # {pending / approved / reject},
                "click_id": click_id,
                # "reject_reason": reason or "cancelled by customer",
                "prd_code": product_code,
            }
        return body
