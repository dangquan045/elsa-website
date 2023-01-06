"""
Document: https://elsacorp.atlassian.net/wiki/spaces/ENG/pages/2654928899/Affiliate+Integration
"""
import json
import os
import logging
import time
from urllib import parse
import base64
import requests
from datetime import timedelta, datetime

from django.test import Client
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.ssl_ import create_urllib3_context
from django.conf import settings
from django.utils import timezone
from api.models import AffiliateTracking, TrackingLeadSource
from api.models_affiliate import AccessTradeCPQLModel
from elsawebsite.discount_plan import DiscountSecond, DiscountFirst
from elsawebsite.utils import zoho, email
from helper.profile import create_retry_decorator
from helper import profile as pf
from zohoelsa.models import LeadsFake, Leads

logger = logging.getLogger(__name__)


class DESAdapter(HTTPAdapter):
    """
    A TransportAdapter that re-enables 3DES support in Requests.
    """
    CIPHERS = (
        'ALL:@SECLEVEL=1'
    )

    def init_poolmanager(self, *args, **kwargs):
        context = create_urllib3_context(ciphers=self.CIPHERS)
        kwargs['ssl_context'] = context
        return super(DESAdapter, self).init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, *args, **kwargs):
        context = create_urllib3_context(ciphers=self.CIPHERS)
        kwargs['ssl_context'] = context
        return super(DESAdapter, self).proxy_manager_for(*args, **kwargs)


def last_exception_handler(func_name, except_str, *args, **kwargs):
    logger.warning('Affiliate tracking exception, saving the case to database')
    try:
        crm_id = args[0]
        web_tracking_lead_source = kwargs.get('web_tracking_lead_source')
    except:
        web_tracking_lead_source = ''
        crm_id = ''

    AffiliateTracking.new(function=func_name, args_dumped=json.dumps(args), kwarg_dumped=json.dumps(kwargs),
                          web_tracking_lead_source=web_tracking_lead_source,
                          crm_id=crm_id,
                          reason=except_str)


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


def _get_click_id(record_id, cookie=None, query_dict=None, query_key='click_id', cookie_key='click_id'):
    click_id = ''
    if query_dict:
        click_id = query_dict.get(query_key)
    if not click_id and cookie:
        click_id = cookie.get(cookie_key)

    if not click_id:
        if not record_id.startswith(settings.NON_ZOHO_PREFIX):
            json_data = Leads.get(record_id)
        else:
            json_data = LeadsFake.get(record_id)
        if json_data:
            click_id = json_data.get('query_dict', {}).get(query_key, '')
        if not click_id:
            _ = TrackingLeadSource.get_tracking(record_id)
            if _ and _.data:
                data = _.data
                click_id = data.get('query_dict', {}).get(query_key, '')
                if not click_id:
                    click_id = data.get('cookie', {}).get(cookie_key, '')
    return click_id


class AccessTradeAPI:
    headers = {
        'Authorization': f'Token {os.getenv("ACCESSTRADE_KEY")}',
        'Content-Type': 'application/json'
    }
    url = 'https://api.accesstrade.vn/v1/postbacks/conversions'
    url_create = url
    url_update = url
    class_name = 'AccessTrade'
    lower_security = False
    domain = 'https://api.accesstrade.vn'
    create_method = 'post'
    close_method = 'put'
    query_key = 'aff_sid'  # query param appear on landing page url, eg. ?aff_sid=
    cookie_key = '_aff_sid'  # cookie key that affiliate script use to save aff_sid

    @classmethod
    def _prepare_new_body(cls, record_id, package, click_id, price, discount, name='', phone='', c_email='',
                          transaction_time=''):
        if not transaction_time:
            transaction_time = (timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        return {
            "conversion_id": record_id,
            "conversion_result_id": "30",
            "tracking_id": click_id,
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
        return cls._call_api(body, method=cls.create_method, url=cls.url_create)

    @classmethod
    def _prepare_close_body(cls, transaction_id, product_code='', close='won',
                            click_id='', reason='', price=0,
                            name='',
                            phone='',
                            c_email=''
                            ):
        if close == 'won':
            body = {
                "transaction_id": transaction_id,
                "status": 1,
                "items": [
                    {
                        "id": product_code,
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
                        "id": product_code,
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
        body = cls._prepare_close_body(*args, **kwargs)
        return cls._call_api(body, method=cls.close_method, url=cls.url_update)

    @classmethod
    def _call_api(cls, body, method='get', url=''):
        if not url:
            url = cls.url
        with requests.Session() as s:
            if cls.lower_security:
                s.mount(cls.domain, DESAdapter())
            if method != 'get':
                res = s.request(method, url, json=body, headers=cls.headers)
            else:
                res = s.get(url, params=body, headers=cls.headers)
            logger.warning(f'{cls.class_name} api method {method} url {res.url} body {body} {res.status_code} {res.text} ')
            if res.status_code != 200:
                email.send_mail_async(settings.ADMIN_MAILS, cls.class_name,
                                      f'{cls.class_name} api method {method} url {res.url}'
                                      f' body {body} {res.status_code} {res.text}', bcc_to_admins=False)
                raise AffiliateException(f'status_code: {res.status_code}')
            return res

    @classmethod
    def _get_clickid(cls, record_id, cookie=None, query_dict=None):
        return _get_click_id(record_id, cookie=cookie, query_dict=query_dict,
                             query_key=cls.query_key, cookie_key=cls.cookie_key)

    @classmethod
    def _get_created_time(cls, lead_id):
        _ = TrackingLeadSource.get_tracking(lead_id)
        transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        return transaction_time

    @classmethod
    def _get_lead_data(cls, record_id):
        if not record_id.startswith(settings.NON_ZOHO_PREFIX):
            json_data = Leads.get(record_id)
            if not json_data:
                lead_info = zoho.get_lead_by_lead_id(record_id)
                if lead_info:
                    try:
                        json_data = json.loads(lead_info)["data"][0]
                    except Exception:
                        logger.exception('get_lead_data')
                        raise
                else:
                    raise AffiliateException(f'no lead info {record_id}')
        else:
            json_data = LeadsFake.get(record_id)
        try:
            package = zoho.get_membership(json_data)
            if not package:
                package = 'lifetime_membership'
            phone = json_data['Phone']
            c_email = json_data['Email']
            name = json_data['Full_Name']
            discount_code = json_data['Discount_Code_Selling_Price']
            price = json_data['Amount']
            return {
                'email': c_email,
                'phone': phone,
                'name': name,
                'membership': package,
                'discount_code': discount_code,
                'amount': price,
            }
        except Exception:
            logger.exception('new_order')
            raise


class AccessTrade(AccessTradeAPI):
    create_new_order = True
    close_won = True
    close_lost = True  # close lost on CRM hook update
    send_lead_to_aff = False  # do not send lead info to Affiliate after form submit
    elsa_crm = True   # send lead info to CRM after form submit
    allow_cod = settings.AFFILIATE_NOT_ALLOW_COD

    @classmethod
    def success_payment_order(cls, record_id, web_tracking_lead_source='', payment_info={}, method='COD', close='won', cookie=None):
        # Create order and close it (using when payment finish)
        if method == "COD" and cls.allow_cod:
            return
        package = payment_info.get('membership')
        try:
            transaction_id = record_id
            # if method != 'COD':
            #     transaction_id = f'{transaction_id}_{round(time.time())}'  # one lead can buy multiple time

            price = payment_info.get('price')
            discount = payment_info.get('discount')
            phone = payment_info.get('phone')
            click_id = cls._get_clickid(record_id, cookie=cookie)
            if cls.create_new_order:
                res = cls.create_order_api(transaction_id, package, click_id, price, discount,
                                     name=payment_info.get('name'), phone=phone, c_email=payment_info.get('email'))
                if not close:
                    return res
            if (close == 'won' and cls.close_won) or (close == 'lost' and cls.close_lost):
                return cls.close_order_api(transaction_id, product_code=package, close=close,
                                           click_id=click_id, reason='', price=price,
                                           name=payment_info.get('name'),
                                           phone=phone,
                                           c_email=payment_info.get('email'))

        except:
            logger.exception('accesstrade_order')
            raise

    @classmethod
    def new_order(cls, record_id, web_tracking_lead_source='', cookie={}, method='COD', order_info={}):
        if method == "COD" and settings.AFFILIATE_NOT_ALLOW_COD:
            return
        # Create new order
        # order_info: create new order only when payoo/momo/... order created -> but that happen multiple time and
        # the third-party script records the order after payment page load (before payoo/momo ... order created)
        if not cls.create_new_order:
            return
        if order_info:
            json_data = order_info
        else:
            json_data = cls._get_lead_data(record_id)
        package = json_data['membership']
        phone = json_data['phone']
        c_email = json_data['email']
        name = json_data['name']
        discount_code = json_data['price_reducing_code']
        if 'actual_amount' in json_data:
            price = json_data['actual_amount']
        else:
            price = json_data['amount']
        # discount_first = DiscountFirst(discount_code, 'vnd')
        # discount_price, list_price = discount_first.get_price_info(None, package)
        # discount = round((discount_price - price) / discount_price)
        discount = 0

        click_id = cls._get_clickid(record_id, cookie=cookie)
        return cls.create_order_api(record_id, package, click_id, price, discount,
                                    name=name, phone=phone, c_email=c_email)

    @classmethod
    def close_lost_order(cls, lead_id, web_tracking_lead_source='', membership='', price=0, reason="", cookie=None):
        if not cls.close_lost:
            return
        transaction_id = lead_id
        click_id = cls._get_clickid(lead_id, cookie=cookie)
        return cls.close_order_api(transaction_id, product_code=membership, close='lost',
                                   click_id=click_id, reason=reason, price=price)

    @classmethod
    def close_lost_order_crm(cls, lead_id, web_tracking_lead_source='', membership='', price=0, reason="", cookie=None):
        # For CRM hook `stage` updated
        if settings.AFFILIATE_NOT_ALLOW_COD:
            return
        return cls.close_lost_order(lead_id, web_tracking_lead_source=web_tracking_lead_source, membership=membership,
                                    price=price, reason=reason, cookie=cookie)


class Adpia(AccessTrade):
    ADPIA_MERCHANT_ID = os.getenv('ADPIA_MERCHANT_ID')
    ADPIA_MERCHANT_PASSWORD = os.getenv('ADPIA_MERCHANT_PASSWORD')
    token = base64.b64encode(f'{ADPIA_MERCHANT_ID}: {ADPIA_MERCHANT_PASSWORD}'.encode('ascii')).decode('ascii')
    headers = {
         'Authorization': f'Authorization {token}',
         'Content-Type': 'application/json'
    }
    url = 'https://api.adpia.vn/merchant/postback/elsa'
    url_create = url
    url_update = url
    class_name = 'Adpia'
    lower_security = True
    domain = 'https://api.adpia.vn'
    create_method = 'post'
    close_method = 'post'
    query_key = 'clickid'  # query param appear on landing page url, eg. ?clickid=
    cookie_key = 'APINFO'  # cookie key that affiliate script use to save clickid

    create_new_order = True
    close_won = True
    close_lost = True
    send_lead_to_aff = False    # not send lead info to Affiliate after form submit
    elsa_crm = True

    @classmethod
    def _prepare_new_body(cls, transaction_id, package, click_id, price, discount, name='', phone='', c_email='',
                          transaction_time=''):
        if not transaction_time:
            transaction_time = (timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        return {
          "order_code": transaction_id,  # -- Mã đơn hàng
          "order_time": transaction_time,
          "order_value": price,
          "clickid": click_id,
          "customer": name,
          "product_code": package,
        }

    @classmethod
    def _prepare_close_body(cls, transaction_id, product_code='', close='lost',
                            click_id='', reason='', price=0,
                            name='',
                            phone='',
                            c_email=''
                            ):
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


class Dinos(AccessTrade):
    headers = None
    url = 'https://api.dinos.vn/api/v1/post_back_campaign_redirect'
    url_create = url
    url_update = url
    class_name = 'Dinos'
    lower_security = False
    domain = 'https://api.dinos.vn'
    create_method = 'get'
    close_method = 'get'
    query_key = 'click_id'  # query param appear on landing page url, eg. ?click_id=
    cookie_key = 'PARTNER_CLICKID'  # cookie key that affiliate script use to save click_id

    create_new_order = False
    close_won = True
    close_lost = False
    send_lead_to_aff = False    # not send lead info to Affiliate after form submit
    elsa_crm = True

    @classmethod
    def _prepare_new_body(cls, record_id, package, click_id, price, discount, name='', phone='', c_email='',
                          transaction_time=''):
        # if not transaction_time:
        #     transaction_time = (timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        return {
            "transaction_id": record_id,  # -- Mã đơn hàng
            # "order_time": transaction_time,
            "total_amount": price,
            "status": "pending",  # {pending / approved / reject},
            "click_id": click_id,
            "email": c_email,
            "prd_code": package,

        }

    @classmethod
    def _prepare_close_body(cls, transaction_id, product_code='', close='lost',
                            click_id='', reason='', price=0,
                            name='',
                            phone='',
                            c_email=''
                            ):
        if close == 'won':
            body = {
                "transaction_id": transaction_id,  # -- Mã đơn hàng
                "total_amount": price,
                "status": "approved",  # {pending / approved / reject},
                "click_id": click_id,
                # "reject_reason": reason,
                "prd_code": product_code,
                "email": c_email,
            }
        else:
            body = {
                "transaction_id": transaction_id,  # -- Mã đơn hàng
                "total_amount": price,
                "status": "reject",  # {pending / approved / reject},
                "click_id": click_id,
                "reject_reason": reason or "cancelled by customer",
                "prd_code": product_code,
            }
        return body


class Rentracks(AccessTrade):
    headers = None
    url = 'https://track.rentracksw.com/secure/es_extra.html'
    url_create = url
    url_update = url
    class_name = 'Rentracks'
    lower_security = False
    domain = 'https://track.rentracksw.com'
    create_method = 'get'
    close_method = 'get'
    query_key = 'rtsp'  # query param appear on landing page url, eg. ?rtsp=
    cookie_key = 'RTSP_CLICKID'  # cookie key that affiliate script use to save click_id

    create_new_order = False
    close_won = True
    close_lost = True
    send_lead_to_aff = True  # send lead info to Affiliate after form submit
    elsa_crm = False

    @classmethod
    def save_lead(cls, request_id, name, phone, email, membership, order_info, query_dict=None, cookie=None, **kwargs):
        click_id = ''
        if query_dict:
            click_id = query_dict.get(cls.query_key)
        if not click_id and cookie:
            click_id = cookie.get(cls.cookie_key)
        return cls.create_order_api(request_id, membership, click_id, order_info.get('Amount'), 0,
                                    name=name, phone=phone, c_email=email)

    @classmethod
    def _prepare_new_body(cls, record_id, package, click_id, price, discount, name='', phone='', c_email='',
                          transaction_time=''):
        # if not transaction_time:
        #     transaction_time = (timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        return {
            "pid": 132283,
            "cinfo": record_id,  # -- Mã đơn hàng
            # "order_time": transaction_time,
            "price": price,
            "status": "pending",  # {pending / approved / reject},
            "reoccur": 1,
            "rtsp": click_id,
            "email": c_email,
            "phone": phone,
            "name": name,
            "prd_code": package,
        }

    @classmethod
    def _prepare_close_body(cls, transaction_id, product_code='', close='lost',
                            click_id='', reason='', price=0,
                            name='',
                            phone='',
                            c_email=''
                            ):
        if close == 'won':
            body = {
                "pid": 132283,
                "cinfo": transaction_id,  # -- Mã đơn hàng
                # "order_time": transaction_time,
                "price": price,
                "status": "approved",  # {pending / approved / reject},
                "reoccur": 1,
                "rtsp": click_id,
                # "reject_reason": reason,
                "prd_code": product_code,
                "email": c_email,
            }
        else:
            body = {
                "pid": 132283,
                "cinfo": transaction_id,  # -- Mã đơn hàng
                # "order_time": transaction_time,
                "price": price,
                "status": "rejected",  # {pending / approved / reject},
                "reoccur": 1,
                "rtsp": click_id,
                "reject_reason": reason or "cancelled by customer",
                "prd_code": product_code,
                "email": c_email,
            }
        return body


class AccessTradeCPQL(AccessTrade):
    # https://interspacevn.atlassian.net/wiki/spaces/AI/pages/884375553/AMP+-+API+T+I+LI+U+T+CH+H+P
    headers = {
        'X-At-User': settings.ACCESSTRADE_CPQL_USER,
        'X-At-User-Type': 'advertiser',
        'X-At-User-Access-Token': settings.ACCESSTRADE_CPQL_KEY,
        'Content-Type': 'application/json'
    }
    class_name = 'AccessTradeCPQL'
    lower_security = False
    domain = ''
    url = settings.ACCESSTRADE_CPQL_API_CREATE
    # url_create = f'{domain}/api/v1/create-conversion' # with product detail
    url_create = url  # no product detail
    # url_update = f'{domain}/api/v1/update-conversion-status'
    url_update = settings.ACCESSTRADE_CPQL_API_UPDATE
    create_method = 'post'
    close_method = 'post'
    query_key = 'click_id'  # query param appear on landing page url, eg. ?click_id=
    cookie_key = '_click_id'  # cookie key that affiliate script use to save click_id
    create_new_order = True
    close_won = True
    close_lost = False  # do not close lost on CRM hook update
    send_lead_to_aff = True  # send lead info to Affiliate after form submit
    elsa_crm = True

    @classmethod
    def _prepare_new_body(cls, transaction_id, click_id,
                          package='', price='', discount='', name='', phone='', c_email='',
                          transaction_time=''):
        # _tmp = timezone.now() + timedelta(hours=7)
        # transaction_time = _tmp.strftime("%Y-%m-%dT%H:%M:%S")
        return {
            "order_id": transaction_id,  # -- Mã đơn hàng
            'action_time': timezone.now().timestamp() * 1000,
            # "action_date_time": transaction_time,
            # "total_sale_amount": {
            #     "amount": price,
            #     "currency": "VND"
            # },
            # "total_discount": {
            #     "amount": price * discount,
            #     "currency": "VND"
            # },
            "click_id": click_id,
            "campaign_id": settings.ACCESSTRADE_CPQL_CAMPAIGN_ID,
            # "customer": name,
            # "product_code": package,
            "currency": "VND",
        }

    @classmethod
    def _save_conversion(cls, transaction_id, conversion_id=None, data={}):
        return AccessTradeCPQLModel.new({
            'crm_lead_id': transaction_id,
            'accesstrade_conversion_id': conversion_id,
            'data': data
        })

    @classmethod
    def _get_conversion_id(cls, lead_id):
        one = AccessTradeCPQLModel.get_one_by_crm_lead_id(lead_id)
        if one:
            return one.accesstrade_conversion_id
        else:
            return None

    @classmethod
    def _prepare_close_body(cls, conversion_id, product_code='', close='lost',
                            click_id='', reason='', price=0,
                            name='',
                            phone='',
                            c_email=''
                            ):
        if close == 'won':
            body = {
                "conversion_id": conversion_id,  # -- Không phải Mã đơn hàng
                # "order_value": price,
                "status": "approved",
                "reason": reason or 'unknown',
                # "product_code": product_code,
            }
        else:
            body = {
                "conversion_id": conversion_id,  # -- Không phải Mã đơn hàng
                # "order_value": price,
                "status": "rejected",
                "reason": reason or "cancelled by customer",
                # "product_code": product_code,
            }
        return body

    @classmethod
    def _get_lead_data(cls, lead_id):
        return {}  # no detail info need for now

    @classmethod
    def new_order(cls, record_id, web_tracking_lead_source='', cookie=None, query_dict=None, method='COD', order_info={}):
        # Create new order
        if not cls.create_new_order:
            return
        if order_info:
            json_data = order_info
        else:
            json_data = cls._get_lead_data(record_id)
        click_id = cls._get_clickid(record_id, cookie=cookie, query_dict=query_dict)
        if not click_id:
            logger.warning(f'Call AccessTrade CPQL API {record_id} click_id {click_id}')
            return None
        res = cls.create_order_api(record_id, click_id)
        res_data = res.json()
        conversion_id = res_data.get("data", {}).get('conversion', {}).get("conversion_id")
        if not conversion_id:
            logger.warning(f'Call AccessTrade CPQL API {record_id} {res_data}')
            return None
        # Save conversion to update later
        cls._save_conversion(record_id, conversion_id,
                             data={
                                 'response': res_data,
                                 'record': json_data
                             })
        return res

    @classmethod
    def close_order(cls, lead_id, close='lost', conversion_id=None, create_new_order=True, reason=None):
        if not conversion_id:
            # conversion_id = cls._get_conversion_id(lead_id)
            one = AccessTradeCPQLModel.get_one_by_crm_lead_id(lead_id)
            if one and one.close:
                # Can not update the updated conversion
                return
            if one:
                conversion_id = one.accesstrade_conversion_id
            else:
                logger.warning(f'AccessTrade CPQL: Close unexisted order lead_id {lead_id} reason {reason} '
                               f'create_new_order {create_new_order}')
                if not create_new_order:
                    return

        if not conversion_id:
            try:
                res = cls.new_order(lead_id)
                # here we are creating a new_order without passing  cookie + query param ->
                # to get click_id -> need to use web_tracking_lead_source
                # if no web_tracking_lead_source -> can not get click_id -> can not create a new_order
                # this is the rare case that there is no order created.
                # TODO: If it happens, check the reason and set web_tracking_lead_source if needed
                if res is None:
                    return
                res_data = res.json()
                conversion_id = res_data.get("data", {}).get("conversion_id")
            except:
                logger.exception('accesstrade CQPL create order')
                return
        res = cls.close_order_api(conversion_id, close=close, reason=reason)
        if res.status_code == 200:
            if res.json()['status'] == 'success':  # or != 'error'
                # Mark record as processed qualify-checking (after update the third-party successful)
                qualified = 1 if close == 'won' else 0
                AccessTradeCPQLModel.mark_item_close(lead_id, qualified=qualified,
                                                     history_info={
                                                        'close': close,
                                                        'reason': reason,
                                                        'create_new_order': create_new_order
                                                     })
            else:
                logger.warning(f'call accesstrade CQPL api {conversion_id} status {res.status_code} {res.text}')
        else:
            logger.warning(f'call accesstrade CQPL api {conversion_id} status {res.status_code} {res.text}')
        return res

    @classmethod
    def close_lost_order(cls, lead_id, web_tracking_lead_source='', membership='', price=0, reason="", cookie=None):
        if not cls.close_lost:
            return
        return cls.close_order(lead_id, close='lost')

    @classmethod
    def close_lost_order_crm(cls, lead_id, web_tracking_lead_source='', membership='', price=0, reason="", cookie=None):
        # For CRM hook `stage` updated
        if settings.AFFILIATE_NOT_ALLOW_COD:
            return
        return cls.close_lost_order(lead_id, web_tracking_lead_source=web_tracking_lead_source, membership=membership,
                                    price=price, reason=reason, cookie=cookie)

    @classmethod
    def success_payment_order(cls, record_id, web_tracking_lead_source='', payment_info={}, method='COD', close='won', cookie=None):
        # postback from successful payment
        # Consider paid user as unqualified lead (CPQL) -> close lost
        # one = AccessTradeCPQLModel.get_one_by_crm_lead_id(record_id)  # duplicated check
        # if one and one.close:
        #     return
        return cls.close_order(record_id, close='lost', create_new_order=False, reason='paid immediate')

    @classmethod
    def save_lead(cls, lead_id, name, phone, email, membership, order_info, query_dict=None, cookie=None, **kwargs):
        if lead_id.startswith(settings.NON_ZOHO_PREFIX):
            return None
        order_info.update({
            'name': name,
            'phone': phone,
            'email': email,
        })
        return cls.new_order(lead_id,  cookie=cookie, query_dict=query_dict,
                             method='COD', order_info=order_info)


class Ecomobi(AccessTrade):
    # https://docs.google.com/document/d/1p0IyI7Sg5DrIWoHRqUqI3n6eSCzwsTuTNQEe-65FHhc/edit
    # https://docs.google.com/document/d/1PAity9ANajR2aDkRKo_gN9tZ-HO52u8LD27Bg1x0ckg/edit
    # http://dev-go.ecotrackings.com/?token=MMTTOwxzvaBybkwzXdCDv&url=https%3A%2F%2Fvn.elsaspeak.com%2Fecomobi%2F
    headers = {}
    class_name = 'Ecomobi'
    lower_security = False
    domain = ''
    url = settings.ECOMOBI_API
    url_create = url
    url_update = url
    create_method = 'post'
    close_method = 'post'
    query_key = 'traffic_id'  # query param appear on landing page url, eg. ?click_id=
    cookie_key = 'eco_traffic_id'  # cookie key that affiliate script use to save click_id
    create_new_order = False
    close_won = True
    close_lost = False  # do not close lost on CRM hook update
    send_lead_to_aff = False  # send lead info to Affiliate after form submit
    elsa_crm = True
    allow_cod = False

    @classmethod
    def _prepare_close_body(cls, transaction_id, product_code='', close='won',
                            click_id='', reason='', price=0, discount=0,
                            name='',
                            phone='',
                            c_email='',
                            payment_info={},
                            user_ip=''
                            ):
        _tmp = timezone.now() + timedelta(hours=7)
        transaction_time = _tmp.strftime("%Y-%m-%d %H:%M:%S")
        package_dict = payment_info.get('package_dict')
        if package_dict:
            products = [
                {
                    "id": key,
                    "sku": key,
                    "name": key,
                    "category_id": item['product_type'],
                    "category_name": item['product_type'],
                    "price": item['price'],
                    "quantity": item['quantity'],
                    "commission": item['amount'] * 0.2,
                    "status_code": 1,
                    "link": 'http://vn.elsaspeak.com/ecomobi',
                    "note": '',
                }
                for key, item in package_dict.items()
            ]
        else:
            products = [{
                "id": product_code,
                "sku": product_code,
                "name": product_code,
                "category_id": product_code,
                "category_name": product_code,
                "price": price,
                "quantity": 1,
                "commission": price * 0.2,
                "status_code": 1,
                "link": 'http://vn.elsaspeak.com/ecomobi',
                "note": '',
            }]
        return {
              "token": settings.ECOMOBI_TOKEN,
              "offer_id" : settings.ECOMOBI_OFFER_ID,
              "transaction_id": transaction_id,
              "transaction_time" : transaction_time,
              "session_ip": user_ip,
              "traffic_id": click_id,
              "discount":  discount,
              "products":   products
            }

    @classmethod
    def success_payment_order(cls, record_id, web_tracking_lead_source='', payment_info={}, method='COD', close='won',
                              cookie=None):
        # Create order and close it (using when payment finish)
        if method == "COD" and cls.allow_cod:
            return
        package = payment_info.get('membership')
        try:
            transaction_id = record_id
            price = payment_info.get('price')
            discount = payment_info.get('discount')
            phone = payment_info.get('phone')
            click_id = ''
            user_ip = ''
            if not record_id.startswith(settings.NON_ZOHO_PREFIX):
                json_data = Leads.get(record_id)
            else:
                json_data = LeadsFake.get(record_id)
            if json_data:
                user_ip = json_data.get('user_ip', '')
                click_id = json_data.get('query_dict', {}).get(cls.query_key, '')
                if not click_id:
                    click_id = json_data.get('cookie', {}).get(cls.cookie_key, '')
                if not user_ip:
                    user_ip = json_data.get('cookie', {}).get('user_ip', '')

            if not click_id:
                _ = TrackingLeadSource.get_tracking(record_id)
                if _ and _.data:
                    data = _.data
                    user_ip = user_ip or data.get('user_ip', '')
                    click_id = data.get('query_dict', {}).get(cls.query_key, '')
                    if not click_id:
                        click_id = data.get('cookie', {}).get(cls.cookie_key, '')
                    if not user_ip:
                        user_ip = json_data.get('cookie', {}).get('user_ip', '')

            if close == 'won':
                return cls.close_order_api(transaction_id, product_code=package, close=close,
                                           click_id=click_id, reason='', price=price, discount=discount,
                                           name=payment_info.get('name'),
                                           phone=phone,
                                           c_email=payment_info.get('email'),
                                           payment_info=payment_info,
                                           user_ip=user_ip)

        except:
            logger.exception('accesstrade_order')
            raise


class Adflex(AccessTrade):
    headers = {}
    class_name = 'Adflex'
    lower_security = False
    domain = ''
    url = settings.ADFLEX_API
    url_create = url
    url_update = url
    create_method = 'get'
    close_method = 'get'
    query_key = 'adf_click'  # query param appear on landing page url, eg. ?click_id=
    cookie_key = 'adf_click'  # cookie key that affiliate script use to save click_id
    create_new_order = False
    close_won = True
    close_lost = False  # do not close lost on CRM hook update
    send_lead_to_aff = False  # send lead info to Affiliate after form submit
    elsa_crm = True
    allow_cod = False

    @classmethod
    def _prepare_close_body(cls, transaction_id, product_code='', close='lost',
                            click_id='', reason='', price=0,
                            name='',
                            phone='',
                            c_email=''
                            ):
        if close == 'won':
            # https://s2s.adflex.vn/v2/cpa/advertisers/elsa/postbacks.json?phone=0908765432&name=Lam&product_id=lifetime_membership&click_id=63b404455fb5fa00409b1097&transaction_id=6432100&time=1672740769&address=Hanoi&quantity=1&api_key=xGfS24511OqpkVV5mcL9&offer_id=elsaspeak-vn&status=-1
            body = {
                "transaction_id": transaction_id,  # -- Mã đơn hàng
                "time": int(timezone.now().timestamp()),
                # "price": price,
                "status": "1",  # {pending 0/ approved 1/ reject -1},
                "click_id": click_id,
                # "reject_reason": reason,
                "product_id": product_code,
                # "email": c_email,
                "name": name,
                "phone": phone,
                "quantity": 1,
                "api_key": settings.ADFLEX_TOKEN,
                "offer_id": settings.ADFLEX_OFFER_ID,
                "address": ""
            }
        else:
            body = {
                "transaction_id": transaction_id,  # -- Mã đơn hàng
                "time": int(timezone.now().timestamp()),
                # "price": price,
                "status": "-1",  # {pending 0/ approved 1/ reject -1},
                "click_id": click_id,
                # "reject_reason": reason,
                "product_id": product_code,
                # "email": c_email,
                "name": name,
                "phone": phone,
                "quantity": 1,
                "api_key": settings.ADFLEX_TOKEN,
                "offer_id": settings.ADFLEX_OFFER_ID,
                "address": ""
            }
        return body


class AffTest(Rentracks):
    url = '/api/aff-test'
    class_name = 'AffTest'
    lower_security = False
    domain = settings.DOMAIN

    @classmethod
    def _call_api(cls, body, method='get'):
        s = Client()
        res = s.get(cls.url, body)
        return res


def get_class(lead_source):
    _ = {
        'Affiliate_ACCESSTRADE': AccessTrade,
        'Affiliate_ADPIA': Adpia,
        'Affiliate_dinos': Dinos,
        'Affiliate_Rentracks': Rentracks,
        'Affiliate_TESTING': AffTest,
        'VNCO_ACCESSTRADE': AccessTradeCPQL,
        'VNCO_ECOMOBI': Ecomobi,
        'VNCO_ADFLEX': Adflex,
    }
    return _.get(lead_source)


def get_class_cpql(lead_source):
    _ = {
        'VNCO_ACCESSTRADE': AccessTradeCPQL,
    }
    return _.get(lead_source)


class AffiliateRerun:
    @staticmethod
    def _success_payment_order(*args, **kwargs):
        return _success_payment_order(*args, **kwargs)

    @staticmethod
    def _order_close_lost(*args, **kwargs):
        return _order_close_lost(*args, **kwargs)

    @staticmethod
    def _order_cod_close_lost(*args, **kwargs):
        return _crm_postback_lost(*args, **kwargs)

    @staticmethod
    def _create_order(*args, **kwargs):
        return _create_order(*args, **kwargs)

    @staticmethod
    def _save_lead(*args, **kwargs):
        return _save_lead(*args, **kwargs)


@_retry
def _success_payment_order(lead_source, *args, **kwargs):
    _ = get_class(lead_source)
    if _:
        return _.success_payment_order(*args, **kwargs)


@_retry
def _crm_postback_lost(lead_source, *args, **kwargs):
    _ = get_class(lead_source)
    if _:
        return _.close_lost_order_crm(*args, **kwargs)


@_retry
def _order_close_lost(lead_source, *args, **kwargs):
    _ = get_class(lead_source)
    if _:
        return _.close_lost_order(*args, **kwargs)


@_retry
def _create_order(lead_source, *args, **kwargs):
    _ = get_class(lead_source)
    if _:
        return _.new_order(*args, **kwargs)


@_retry
def _save_lead(lead_source, *args, **kwargs):
    _ = get_class(lead_source)
    if _:
        return _.save_lead(*args, **kwargs)


class AffiliateNonAsync:
    @staticmethod
    def saving_lead_option(lead_source):
        c = get_class(lead_source)
        if c:
            return {
                'send_lead_to_aff': c.send_lead_to_aff,  # send lead info to Affiliate after form submit
                'send_lead_to_elsa_crm': c.elsa_crm   # send lead info to CRM after form submit
            }
        else:
            return {}

    @staticmethod
    def new_lead_postback(lead_source, request_id, name, phone, email, membership, order_info, query_dict=None,
                          cookie=None, **kwargs):
        # For landing page form submit (to payment page)
        return _save_lead(lead_source, request_id, name, phone, email, membership, order_info, query_dict=query_dict,
                          cookie=cookie, **kwargs)

    @staticmethod
    def new_order_postback(lead_source, lead_id, web_tracking_lead_source='', cookie=None, method="COD"):
        # currently: only new COD order
        return _create_order(lead_source, lead_id, web_tracking_lead_source=web_tracking_lead_source, method=method, cookie=cookie)

    @staticmethod
    def crm_postback_lost(lead_source, lead_id, web_tracking_lead_source='', membership='', price=0, reason="",
                          cookie=None):
        # For CRM hook `stage` updated
        return _crm_postback_lost(lead_source, lead_id, web_tracking_lead_source=web_tracking_lead_source,
                                  membership=membership, price=price, reason=reason, cookie=cookie)

    # @staticmethod
    # def postback_lost(lead_source, lead_id, web_tracking_lead_source='', membership='', price=0, reason="",
    #                       cookie=None):
    #     return _order_close_lost(lead_source, lead_id, web_tracking_lead_source=web_tracking_lead_source,
    #                              membership=membership, price=price, reason=reason, cookie=cookie, )

    @staticmethod
    def success_payment_postback(lead_source, lead_id, web_tracking_lead_source='', payment_info={}, method='COD', close='won', cookie=None):
        """
        postback from online/COD payment success
        """
        return _success_payment_order(lead_source, lead_id, web_tracking_lead_source=web_tracking_lead_source,
                                      payment_info=payment_info, method=method, close=close,
                      cookie=cookie)


class Affiliate:
    @staticmethod
    def saving_lead_option(lead_source):
        # To check if send lead to CRM or to the partner
        c = get_class(lead_source)
        if c:
            return {
                'send_lead_to_aff': c.send_lead_to_aff,  # send lead info to Affiliate after form submit
                'send_lead_to_elsa_crm': c.elsa_crm
            }
        else:
            return {}

    @staticmethod
    def new_lead_postback(*args, **kwargs):
        # To be called on lead submissions (new lead created) if send_lead_to_aff = True (send_lead_to_aff=True)
        return AffiliateNonAsync.new_lead_postback(*args, **kwargs)

    @staticmethod
    @pf.run_async_in_thread
    def new_order_postback(*args, **kwargs):
        # To be called on new order creations (for now: applying for COD order only)
        return AffiliateNonAsync.new_order_postback(*args, **kwargs)

    @staticmethod
    def crm_postback_lost(*args, **kwargs):
        # To be called on order closing lost (COD)
        return AffiliateNonAsync.crm_postback_lost(*args, **kwargs)

    @staticmethod
    def success_payment_postback(*args, **kwargs):
        # To be called on success payment (online payment (create and close at the sametime) + COD)
        return AffiliateNonAsync.success_payment_postback(*args, **kwargs)