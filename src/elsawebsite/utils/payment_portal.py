import base64
import hashlib
import hmac
import json
import logging
import re
import urllib.parse
import datetime
import uuid
import jwt
from observability.otel import capture_exception
from django.conf import settings
from django.utils import timezone
import pytz
import requests
from instamojo_wrapper import Instamojo
import xendit
import time

from elsawebsite.utils.vnpay import VNPAY
from elsawebsite.utils import voucher_util, zoho, s3
from elsawebsite.elsa_dw.paypal.auth import token_handler
from helper import profile as pf
from elsawebsite.utils import zoho, s3, voucher_util

from payoo.models import PayooOrder, MomoOrder, PaypalOrder, MojoOrder, PayooOrder2, XenditOrder, PaymentOrder, \
    StripeSubOrder, StripeOnetimeOrder, ShopeeOrder, PaypalVietnamOrder, My2P2CVietnamOrder, VietnamOrder, \
    My2P2CIndoOrder, PaypalTaiwanOrder, PaypalIndoOrder, PaypalSeaOrder, PaypalHongkongOrder, \
    PaypalBrazilOrder, AfteeTaiwanOrder, PagSeguroOrder

from observability.otel import capture_exception

logger = logging.getLogger(__name__)

__all__ = ['generate_momo_url', 'generate_payoo_order', 'generate_payoo_params',
           'PayooTweak', 'MomoTweak', 'get_payment_product']


class Tweak:
    @staticmethod
    def sign(raw_sign):
        return raw_sign

    @staticmethod
    def combine_info_v2(**kwargs):
        return base64.b64encode(json.dumps(kwargs).encode('utf-8')).decode("utf-8")

    @staticmethod
    def break_info_v2(combine):
        _ = base64.b64decode(combine.encode('utf-8')).decode('utf-8')
        return json.loads(_)

    @staticmethod
    def combine_info(*args):
        _ = '__'.join(args)
        return base64.b64encode(_.encode('utf-8')).decode("utf-8")

    @staticmethod
    def break_info(combine):
        _ = base64.b64decode(combine.encode('utf-8')).decode('utf-8')
        return _.split('__')

    @staticmethod
    def create_order_no(crm_id):
        return crm_id

    @staticmethod
    def get_user_info(order_no):
        return order_no


class Tweak2(Tweak):
    _model = PaymentOrder
    _prefix = ''

    @classmethod
    def build_order_no(cls, order_id):
        # Not for VN payment: there is no random part (1 order id <-> 1 order no)
        order_no = f"{cls._prefix}{order_id}"
        return order_no

    @classmethod
    def create_order_no(cls, order_id, session='', data=None):
        # Need to be unique on dynamo table
        order_no = cls.build_order_no(order_id)
        cls._model.update_or_create(order_no=order_no, session=session, data=data)
        return order_no

    @staticmethod
    def combine_info(*args):
        _ = '__'.join(args)
        return _

    @staticmethod
    def break_info(combine):
        _ = combine
        return _.split('__')

    @classmethod
    def get_order_id_by_session(cls, session):
        try:
            today = timezone.now().date()
            _order = cls._model.objects.filter(session=session, created__date=today).order_by('-created').first()
            return _order.order_no if _order else None
        except:
            logger.exception(f'No record found for session {session} in {cls._model.__name__}')
            return None

    @classmethod
    def get_user_info(cls, order_no):
        session = cls.get_order_session(order_no)
        return cls.break_info(session)

    @classmethod
    def get_order_session(cls, order_no):
        try:
            _order = cls._model.get(order_no)
            return _order.session
        except:
            # return ''
            logger.exception(f'No record found for order no {order_no} in {cls._model.__name__}')
            raise

    @classmethod
    def get_data(cls, order_no):
        try:
            _order = cls._model.get(order_no)
            return _order.data
        except:
            return None

    @classmethod
    def get_all_data(cls, order_no):
        try:
            _order = cls._model.get(order_no)
            session = _order.session
            return {
                'order_info': cls.break_info(session),
                'data': _order.data,
                'extra': _order.data,
            }
        except:
            return None


class PayPalTweak(Tweak2):
    paypal_sign = 'PAYPAL_'
    _model = PaypalOrder
    _prefix = settings.PAYPAL_METHOD

    @classmethod
    def build_order_no(cls, order_id):
        # Not for VN payment: there is no random part (1 order id <-> 1 order no)
        order_no = f'{cls.paypal_sign}{order_id}_paypal_{str(uuid.uuid4())[:4]}'
        return order_no

    @staticmethod
    def sign(raw_sign):
        secret_key = settings.SECRET_KEY
        h = hmac.new(secret_key.encode(), raw_sign.encode(), hashlib.sha256)
        signature = h.hexdigest()
        return signature

    @classmethod
    def get_crm_id(cls, order_no):
        _ = order_no.split('_paypal_')
        paypal_crm_id = _[0]
        if paypal_crm_id.startswith(cls.paypal_sign):
            crm_id = paypal_crm_id[len(cls.paypal_sign):]
        else:
            crm_id = paypal_crm_id
        return crm_id

    @classmethod
    def get_user_info(cls, order_no):
        _ = order_no.split('_paypal_')
        paypal_crm_id = _[0]
        if paypal_crm_id.startswith(PayPalTweak.paypal_sign):
            crm_id = paypal_crm_id[len(PayPalTweak.paypal_sign):]
        else:
            crm_id = paypal_crm_id
        session = PayPalTweak.get_order_session(order_no)
        return crm_id, session

    @classmethod
    def get_order_session(cls, order_no):
        try:
            _order = PaypalOrder.get(order_no)
            return _order.session
        except:
            try:
                _order = PayooOrder.get(order_no)
                return _order.session
            except:
                pass
            return ''

    @staticmethod
    def combine_info(*args):
        _ = '__'.join(args)
        return base64.b64encode(_.encode('utf-8')).decode("utf-8")

    @staticmethod
    def break_info(combine):
        _ = base64.b64decode(combine.encode('utf-8')).decode('utf-8')
        return _.split('__')


class MojoTweak(Tweak2):
    _model = MojoOrder
    _prefix = settings.INSTAMOJO_METHOD


class XenditTweak(Tweak2):
    _model = XenditOrder
    _prefix = settings.XENDIT_METHOD


class StripeSubTweak(Tweak2):
    _model = StripeSubOrder
    _prefix = settings.STRIPESUB_METHOD


class StripeOnetimeTweak(Tweak2):
    _model = StripeOnetimeOrder
    _prefix = settings.STRIPE_METHOD


@pf.run_async_in_thread
def vietnam_order(**kwargs):
    try:
        VietnamOrder.update_or_create(**kwargs)
    except:
        pass


class VNTweak(Tweak2):
    _model = VietnamOrder

    @classmethod
    def create_order_no(cls, order_id, session='', data=None):
        # Need to be unique on dynamo table
        order_no = cls.build_order_no(order_id)
        if cls._model is not VietnamOrder:
            cls._model.update_or_create(order_no=order_no, session=session, data=data)
            # TODO: migrate/backup to 1 database
            vietnam_order(order_no=order_no, session=session, data=data)
        else:
            VietnamOrder.update_or_create(order_no=order_no, session=session, data=data)
        return order_no

    @classmethod
    def build_order_no(cls, user_id):
        # Vietnam payment 1 crm id <-> many order no
        order_no = f"{user_id}_{cls._prefix}_{str(uuid.uuid4())[:4]}"
        return order_no

    @classmethod
    def get_user_id(cls, order_no):
        user_id = order_no.split(f"_{cls._prefix}_")[0]
        return user_id

    @classmethod
    def get_user_info(cls, order_no):
        # TODO: use json data column
        session = cls.get_order_session(order_no)
        return cls.break_info(session)

    @classmethod
    def get_user_info_v2(cls, order_no):
        data = cls.get_data(order_no)
        if data:
            name = data.get('name', '')
            crm_id = data.get('crm_id', '')
            membership = data.get('membership', '')
            discount_code = data.get('discount_code', '')
            price_reducing_code = data.get('price_reducing_code', '')
            c_email = data.get('email', '')
            phone = data.get('phone', '')
            lead_source = data.get('lead_source', '')
            is_upgrade = data.get('is_upgrade', False)
            _type = data.get('data_type', '')
            return crm_id, membership, phone, c_email, discount_code, price_reducing_code, _type, name, lead_source, is_upgrade
        else:
            return cls.get_user_info(order_no)

    @classmethod
    def get_crm_id_and_session(cls, order_no):
        session = cls.get_order_session(order_no)
        crm_id = cls.get_user_id(order_no)
        return crm_id, session

    @staticmethod
    def get_first_discount_multiple_membership_info_dict(membership, discount_code='', currency=''):
        from elsawebsite.discount_plan import DiscountFirst
        memberships = zoho.break_quantity_memberships(membership)
        discount_first = DiscountFirst(discount_code, currency)
        result = {}
        items = []
        membership_discount_first = {}
        try:
            for name in memberships:
                membership_discount_first = discount_first.get(name)
                result[name] = membership_discount_first

            package_data = s3.get_subform_packages()
            if not package_data:
                package_data = None

            for name in memberships:
                item_info = {
                    "item_category": voucher_util.product_code_to_product_type(name, None),
                    "item_count": memberships[name] or 1,
                    "item_name": package_data.get(name) if package_data else result[name]["order_description"],
                    "item_price": result[name]["discount_price"],
                    "shop_item_id": name,
                }
                items.append(item_info)
        except Exception as e:
            logger.exception(f"Error getting first discount multiple membership info: {str(e)}")
            capture_exception(e)
            return []
        return items

class MomoTweak(VNTweak):
    _model = MomoOrder
    _prefix = settings.MOMO_METHOD

    @staticmethod
    def combine_info(*args):
        try:
            _ = '__'.join(args)
        except:
            raise ValueError(f'combine_info {args}')
        return base64.b64encode(_.encode('utf-8')).decode("utf-8")

    @staticmethod
    def break_info(combine):
        _ = base64.b64decode(combine.encode('utf-8')).decode('utf-8')
        return _.split('__')


class PayooTweak(VNTweak):
    _model = PayooOrder2
    _prefix = settings.PAYOO_METHOD

    @staticmethod
    def combine_info(*args):
        _ = '__'.join(args)
        return base64.b64encode(_.encode('utf-8')).decode("utf-8")

    @staticmethod
    def break_info(combine):
        _ = base64.b64decode(combine.encode('utf-8')).decode('utf-8')
        return _.split('__')


class ShopeeTweak(VNTweak):
    _model = ShopeeOrder
    _prefix = settings.SHOPEE_METHOD


class PaypalVietnamTweak(VNTweak):
    _model = PaypalVietnamOrder
    _prefix = settings.PAYPAL_VIETNAM_METHOD

class PaypalIndoTweak(VNTweak):
    _model = PaypalIndoOrder
    _prefix = settings.PAYPAL_VIETNAM_METHOD

class PaypalTaiwanTweak(VNTweak):
    _model = PaypalTaiwanOrder
    _prefix = settings.PAYPAL_VIETNAM_METHOD

class PaypalSeaTweak(VNTweak):
    _model = PaypalSeaOrder
    _prefix = settings.PAYPAL_VIETNAM_METHOD

class PaypalHongkongTweak(VNTweak):
    _model = PaypalHongkongOrder
    _prefix = settings.PAYPAL_VIETNAM_METHOD


class PaypalBrazilTweak(VNTweak):
    _model = PaypalBrazilOrder
    _prefix = settings.PAYPAL_VIETNAM_METHOD


class PagSeguroTweak(VNTweak):
    _model = PagSeguroOrder
    _prefix = settings.PAGSEGURO_METHOD

    @staticmethod
    def format_brazil_phone(phone):
        if phone.startswith('+55'):
            phone = phone[3:]
        elif phone.startswith('55'):
            phone = phone[2:]
        # Remove all non-digit characters
        phone = re.sub(r'\\D', '', phone)
        # Truncate to 11 digits max
        return phone[:11]

class AfteeTaiwanTweak(VNTweak):
    _model = AfteeTaiwanOrder
    _prefix = settings.AFTEE_TAIWAN_METHOD

    @staticmethod
    def get_pricing_multiple_membership_info_dict(membership, discount_code='', currency='', price_reducing_code='', combo=False, amount=0):
        from elsawebsite.discount_plan import DiscountFirst, DiscountSecond
        memberships = zoho.break_quantity_memberships(membership)
        result = {}
        items = []
        discount_first = DiscountFirst(discount_code, currency)
        package_data = s3.get_subform_packages()
        if not package_data:
            package_data = {}

        if price_reducing_code:
            discount_second = DiscountSecond(price_reducing_code)
            if discount_second:   # CASE 1.2:  discount found
                if not combo:
                    for name in memberships:
                        item_info = {
                            "item_category": voucher_util.product_code_to_product_type(name, None),
                            "item_count": memberships[name] or 1,
                            "item_name": package_data.get(name) if package_data else discount_first.get(name)['order_description'],
                            "item_price": discount_second.price(discount_code, currency, name) * memberships[name],
                            "shop_item_id": name,
                        }
                        items.append(item_info)
        else:
            membership_discount_first = {}
            try:
                for name in memberships:
                    membership_discount_first = discount_first.get(name)
                    result[name] = membership_discount_first

                for name in memberships:
                    item_info = {
                        "item_category": voucher_util.product_code_to_product_type(name, None),
                        "item_count": memberships[name] or 1,
                        "item_name": package_data.get(name) if package_data else result[name]["order_description"],
                        "item_price": result[name]["discount_price"],
                        "shop_item_id": name,
                    }
                    items.append(item_info)
            except Exception as e:
                logger.exception(f"Error getting first discount multiple membership info: {str(e)}")
                capture_exception(e)
                return []

        total_item_price = sum([item['item_price'] for item in items])
        if total_item_price != amount:
            items = [{
                "item_category": "Undefined",
                "item_count": 1,
                "item_name": membership,
                "item_price": amount,
                "shop_item_id": membership.replace(" ", ""),
            }]

        return items

    def generate_taiwan_aftee_params(self, crm_id, membership, amount, currency, order_description,
                                    discount_code, email, phone, name,
                                    data_type='LEAD', price_reducing_code='', lead_source='',
                                    check_external_vouchers=[], combo=False, **kwargs):

        is_upgrade = kwargs.get('is_upgrade', False)
        user_id = kwargs.get('user_id', '')
        site_code = kwargs.get('site_code', '')
        session = AfteeTaiwanTweak.combine_info(crm_id, membership, name, phone, email, data_type,
                                                discount_code, price_reducing_code,
                                                lead_source)
        order_no = AfteeTaiwanTweak.create_order_no(crm_id, session=session,
                                            data={
                                                "crm_id": crm_id,
                                                "membership": membership,
                                                "name": name,
                                                "email": email,
                                                "phone": phone,
                                                "discount_code": discount_code,
                                                "price_reducing_code": price_reducing_code,
                                                "lead_source": lead_source,
                                                "amount": amount,
                                                "check_external_vouchers": check_external_vouchers,
                                                "actual_amount": amount,
                                                "currency": currency,
                                                "combo": combo,
                                                "data_type": data_type,
                                                "order_description": order_description,
                                                "method": settings.AFTEE_TAIWAN_METHOD,
                                                "is_upgrade": is_upgrade,
                                                "user_id": user_id,
                                                "site_code": site_code,
                                            }
                                            )
        return_url = f"{settings.DOMAIN}/payment/thank-you/aftee-tw?order_no={order_no}"

        headers = {"Content-Type": "application/json"}
        items = []
        user_no = f"{crm_id}_{uuid.uuid4()}"
        additional_info_code = ""
        try:
            items = self.get_pricing_multiple_membership_info_dict(membership, discount_code, currency, price_reducing_code, combo, amount)
            if len(items) > 0:
                items_concat = ''.join(
                    ''.join(str(item[key]) for key in ["item_category", "item_count", "item_name", "item_price", "shop_item_id"])
                    for item in items
                )
            else:
                items_concat = ''

            payment_value_str = f"{settings.AFTEE_SECRET_KEY},{amount}{additional_info_code}{name}{email}{phone}{items_concat}true{user_no}"
            checksum_hash = hashlib.sha256(payment_value_str.encode('utf-8')).hexdigest()
            checksum = base64.b64encode(checksum_hash.encode('utf-8')).decode('utf-8')

            payment_data = {
                "amount": amount, #has_checksum
                "checksum": checksum,
                "customer": { #has_checksum
                    "additional_info_code": additional_info_code, #has_checksum
                    "address": "",
                    "customer_name": name,
                    "email": email,
                    "phone_number": phone,
                },
                "description_trans": "", #has_checksum
                "items": items, #has_checksum
                "return_url": return_url,
                "sales_settled": True, #has_checksum
                "shop_transaction_no": order_no,
                "transaction_options": [],
                "user_no": user_no, #has_checksum
            }
            logger.info(f"Aftee pre-register payment data: {payment_data}")
            # Call API pre-register
            request = requests.post(
                f"{settings.AFTEE_AUTH_URL}/v1/transactions/pre_register",
                headers=headers,
                json={
                    "pre_token": "",
                    "pub_key": settings.AFTEE_PUBLIC_KEY,
                    "payment": payment_data,
                },
                timeout=(4, 6)
            )

            response_data = request.json()
            if request.status_code != 201:
                logger.error(f"Aftee pre-register failed: {response_data}")
                return {"error": response_data.get("errors", [])}
            return {
                "checkout_url": f"{settings.AFTEE_AUTH_URL}/settlement/{response_data.get('shop_transaction_no')}?identifier={response_data.get('pre_register_identifier')}",
            }
        except Exception as e:
            logger.exception(f"Fail pre-register with Aftee: {str(e)}")
            capture_exception(e)
            return {"error": str(e)}


class My2C2PVietnamTweak(VNTweak):
    _model = My2P2CVietnamOrder
    _prefix = settings.MY2C2P_VIETNAM_METHOD


class My2C2PIndoTweak(VNTweak):
    _model = My2P2CIndoOrder
    _prefix = settings.MY2C2P_INDO_METHOD


class VNPayTweak(VNTweak):
    # _model = None
    _prefix = settings.VNPAY_METHOD


def no_accent_vietnamese(s):
    s = re.sub('[áàảãạăắằẳẵặâấầẩẫậ]', 'a', s)
    s = re.sub('[ÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬ]', 'A', s)
    s = re.sub('[éèẻẽẹêếềểễệ]', 'e', s)
    s = re.sub('[ÉÈẺẼẸÊẾỀỂỄỆ]', 'E', s)
    s = re.sub('[óòỏõọôốồổỗộơớờởỡợ]', 'o', s)
    s = re.sub('[ÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢ]', 'O', s)
    s = re.sub('[íìỉĩị]', 'i', s)
    s = re.sub('[ÍÌỈĨỊ]', 'I', s)
    s = re.sub('[úùủũụưứừửữự]', 'u', s)
    s = re.sub('[ÚÙỦŨỤƯỨỪỬỮỰ]', 'U', s)
    s = re.sub('[ýỳỷỹỵ]', 'y', s)
    s = re.sub('[ÝỲỶỸỴ]', 'Y', s)
    s = re.sub('đ', 'd', s)
    s = re.sub('Đ', 'D', s)
    return s


def generate_vnpay_params(crm_id, membership, amount, currency, order_description,
                          discount_code, email, phone, name,
                          data_type='LEAD', price_reducing_code='', lead_source='',
                          check_external_vouchers=[], combo=False, user_ip=''):
    # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
    session = VNPayTweak.combine_info(crm_id, membership, name, phone, email,  data_type,
                                      discount_code, price_reducing_code,
                                      lead_source)
    order_no = VNPayTweak.create_order_no(crm_id, session=session,
                                          data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.VNPAY_METHOD,
                                         })
    order_type = '190004' #  Thẻ học trực tuyến/Thẻ hội viên
    order_desc = no_accent_vietnamese(order_description)
    # Build URL Payment
    vnp = VNPAY()
    vnp.requestData['vnp_Version'] = '2.1.0'
    vnp.requestData['vnp_Command'] = 'pay'
    vnp.requestData['vnp_TmnCode'] = settings.VNPAY_TMN_CODE
    vnp.requestData['vnp_Amount'] = int(float(amount)) * 100
    vnp.requestData['vnp_CurrCode'] = 'VND'
    vnp.requestData['vnp_TxnRef'] = order_no
    vnp.requestData['vnp_OrderInfo'] = order_desc
    vnp.requestData['vnp_OrderType'] = order_type
    vnp.requestData['vnp_Locale'] = 'vn'

    vnp.requestData['vnp_CreateDate'] = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    vnp.requestData['vnp_IpAddr'] = user_ip
    vnp.requestData['vnp_ReturnUrl'] = f"{settings.DOMAIN}/payment/thank-you/vnpay"
    vnpay_payment_url = vnp.get_payment_url(settings.VNPAY_PAYMENT_URL, settings.VNPAY_HASH_SECRET_KEY)

    return {
        'vnpay_payment_url': vnpay_payment_url,
        'status': 'OK',
    }


def generate_vietnam_2c2p_params(crm_id, membership, amount, currency, order_description,
                                   discount_code, email, phone, name,
                                   data_type='LEAD', price_reducing_code='', lead_source='',
                                   check_external_vouchers=[], combo=False, **kwargs):
    # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    session = My2C2PVietnamTweak.combine_info(crm_id, membership, name, phone, email,  data_type,
                                              discount_code, price_reducing_code,
                                              lead_source)
    order_no = My2C2PVietnamTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.MY2C2P_VIETNAM_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         })
    header_data = {
      "alg": "HS256",
      "typ": "JWT"
    }

    payload_data = {
        'frontendReturnUrl': f"{settings.DOMAIN}/payment/thank-you/2c2p-vn",
        'backendReturnUrl': f"{settings.DOMAIN}/payment/notify_2c2p_vietnam",
        "merchantID": settings.MY2C2P_VIETNAM_MERCHANT_ID,
        "invoiceNo": order_no,
        "description": order_description,
        "amount": amount,
        "currencyCode": currency.upper(),
        "locale": "th",
        "paymentChannel": ["WEBPAY", "CC", "DPAY", "QR", "COUNTER", "IMBANK"]  # Specify which payment option
    }
    # jwt_payload = jwt_encode(settings.MY2C2P_VIETNAM_SECRET, header_data, payload_data)
    jwt_payload = jwt.encode(payload_data, settings.MY2C2P_VIETNAM_SECRET, algorithm="HS256", headers=header_data)
    if isinstance(jwt_payload, bytes):
        jwt_payload = jwt_payload.decode('utf-8')
    response = requests.post(settings.MY2C2P_ENDPOINT, json={'payload': jwt_payload})
    try:
        res = response.json()
        payload = jwt.decode(res['payload'], settings.MY2C2P_VIETNAM_SECRET, algorithms=["HS256"])
    except:
        logger.exception(f'2C2P response {response.text}')
        raise
    return {
        **payload,
        'status': 'OK' if payload.get('respCode') == '0000' else 'Fail',
        # 'order_no': order_no,
        # 'amount': amount,
        # 'currency_code': currency.upper(),
        # 'item_name': order_description
    }


def generate_indo_2c2p_params(crm_id, membership, amount, currency, order_description,
                                   discount_code, email, phone, name,
                                   data_type='LEAD', price_reducing_code='', lead_source='',
                                   check_external_vouchers=[], combo=False, **kwargs):
    # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    session = My2C2PIndoTweak.combine_info(crm_id, membership, name, phone, email,  data_type,
                                              discount_code, price_reducing_code,
                                              lead_source)
    order_no = My2C2PIndoTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.MY2C2P_INDO_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         })
    header_data = {
      "alg": "HS256",
      "typ": "JWT"
    }

    payload_data = {
        'frontendReturnUrl': f"{settings.DOMAIN}/payment/thank-you/2c2p-indo",
        'backendReturnUrl': f"{settings.DOMAIN}/payment/notify_2c2p_indo",
        "merchantID": settings.MY2C2P_INDO_MERCHANT_ID,
        "invoiceNo": order_no,
        "description": order_description,
        "amount": amount,
        "currencyCode": currency.upper(),
        "locale": "id",
        "paymentChannel": ["WEBPAY", "CC", "DPAY", "QR", "COUNTER", "IMBANK"]  # Specify which payment option
    }
    # jwt_payload = jwt_encode(settings.MY2C2P_VIETNAM_SECRET, header_data, payload_data)
    jwt_payload = jwt.encode(payload_data, settings.MY2C2P_INDO_SECRET, algorithm="HS256", headers=header_data)
    if isinstance(jwt_payload, bytes):
        jwt_payload = jwt_payload.decode('utf-8')
    response = requests.post(settings.MY2C2P_ID_ENDPOINT, json={'payload': jwt_payload})
    try:
        res = response.json()
        payload = jwt.decode(res['payload'], settings.MY2C2P_INDO_SECRET, algorithms=["HS256"])
    except:
        logger.exception(f'2C2P response {response.text}')
        return None
    return {
        **payload,
        'status': 'OK' if payload.get('respCode') == '0000' else 'Fail',
        # 'order_no': order_no,
        # 'amount': amount,
        # 'currency_code': currency.upper(),
        # 'item_name': order_description
    }


def create_paypal_order(data):
    paypal_api_url = f"{settings.PAYPAL_BASE_URL}/v2/checkout/orders"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token_handler.get_cached_paypal_access_token()}",
    }

    try:
        response = requests.post(paypal_api_url, headers=headers, json=data)

        if response.status_code == 200:
            order_id = response.json().get("id")
            return order_id
        else:
            logger.error(f"Order creation failed. Error: {response.text}")
            return None
    except Exception as e:
        logger.error(e)
        return None

def paypal_capture_order(order_id):
    paypal_api_url = f"{settings.PAYPAL_BASE_URL}/v2/checkout/orders/{order_id}/capture"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token_handler.get_cached_paypal_access_token()}",
    }

    try:
        response = requests.post(paypal_api_url, headers=headers)
        logger.info(f"PayPal capture order id: {order_id}")
        if response.status_code == 201:
            return response.json()
        else:
            fail_data = json.loads(response.text)
            return fail_data
    except Exception as e:
        logger.error(e)
        return None

def generate_vietnam_paypal_params(crm_id, membership, amount, currency, order_description,
                                   discount_code, email, phone, name,
                                   data_type='LEAD', price_reducing_code='', lead_source='',
                                   check_external_vouchers=[], combo=False, **kwargs):
    # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    session = PaypalVietnamTweak.combine_info(crm_id, membership, name, phone, email, data_type,
                                              discount_code, price_reducing_code,
                                              lead_source)
    order_no = PaypalVietnamTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.PAYPAL_VIETNAM_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         }
                                         )
    return_url = f"{settings.DOMAIN}/payment/thank-you/vietnam-paypal?order_no={order_no}"

    payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "amount": {
                    "currency_code": currency,
                    "value": amount
                },
                "invoice_id": order_no
            }
        ],
        "payment_source": {
            "paypal": {
                "experience_context": {
                    "payment_method_preference": "IMMEDIATE_PAYMENT_REQUIRED",
                    "brand_name": "ELSA Company Limited",
                    "locale": "vi-VN",
                    "landing_page": "LOGIN",
                    "user_action": "PAY_NOW",
                    "return_url": return_url,
                }
            }
        }
    }
    paypal_order_id = create_paypal_order(data=payload)

    return {
        'id': paypal_order_id
    }

def generate_taiwan_paypal_params(crm_id, membership, amount, currency, order_description,
                                   discount_code, email, phone, name,
                                   data_type='LEAD', price_reducing_code='', lead_source='',
                                   check_external_vouchers=[], combo=False, **kwargs):
    # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    session = PaypalTaiwanTweak.combine_info(crm_id, membership, name, phone, email, data_type,
                                              discount_code, price_reducing_code,
                                              lead_source)
    order_no = PaypalTaiwanTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.PAYPAL_VIETNAM_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         }
                                         )
    return_url = f"{settings.DOMAIN}/payment/thank-you/taiwan-paypal?order_no={order_no}"

    payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "amount": {
                    "currency_code": currency,
                    "value": amount
                },
                "invoice_id": order_no
            }
        ],
        "payment_source": {
            "paypal": {
                "experience_context": {
                    "payment_method_preference": "IMMEDIATE_PAYMENT_REQUIRED",
                    "brand_name": "ELSA Company Limited",
                    "locale": "vi-VN",
                    "landing_page": "LOGIN",
                    "user_action": "PAY_NOW",
                    "return_url": return_url,
                }
            }
        }
    }
    paypal_order_id = create_paypal_order(data=payload)

    return {
        'id': paypal_order_id
    }

def generate_brazil_paypal_params(crm_id, membership, amount, currency, order_description,
                                   discount_code, email, phone, name,
                                   data_type='LEAD', price_reducing_code='', lead_source='',
                                   check_external_vouchers=[], combo=False, **kwargs):
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    session = PaypalBrazilTweak.combine_info(crm_id, membership, name, phone, email, data_type,
                                              discount_code, price_reducing_code,
                                              lead_source)
    order_no = PaypalBrazilTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.PAYPAL_VIETNAM_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         }
                                         )
    return_url = f"{settings.DOMAIN}/payment/thank-you/paypal-br?order_no={order_no}"

    payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "amount": {
                    "currency_code": currency,
                    "value": amount
                },
                "invoice_id": order_no
            }
        ],
        "payment_source": {
            "paypal": {
                "experience_context": {
                    "payment_method_preference": "IMMEDIATE_PAYMENT_REQUIRED",
                    "brand_name": "ELSA Company Limited",
                    "locale": "vi-VN",
                    "landing_page": "LOGIN",
                    "user_action": "PAY_NOW",
                    "return_url": return_url,
                }
            }
        }
    }
    paypal_order_id = create_paypal_order(data=payload)

    return {
        'id': paypal_order_id
    }


def generate_pagseguro_params(crm_id, membership, amount, currency, order_description,
                                   discount_code, email, phone, name,
                                   data_type='LEAD', price_reducing_code='', lead_source='',
                                   check_external_vouchers=[], combo=False, **kwargs):
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    session = PagSeguroTweak.combine_info(crm_id, membership, name, phone, email, data_type,
                                              discount_code, price_reducing_code,
                                              lead_source)
    order_no = PagSeguroTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.PAGSEGURO_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         }
                                         )
    return_url = f"{settings.DOMAIN}/payment/thank-you/pagseguro?order_no={order_no}"
    notification_url = f"{settings.DOMAIN}/payment/notify_pagseguro"
    credentials = f"{settings.PAGSEGURO_SHOP_ID}:{settings.PAGSEGURO_SECRET_KEY}"
    auth_encoded = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "authorization": f"Basic {auth_encoded}"
    }
    items = VNTweak.get_first_discount_multiple_membership_info_dict(membership, discount_code, currency)
    formatted_items = []
    if len(items) > 0:
        for item in items:
            item_format = {
                'quantity': item['item_count'],
                'description': item['item_name'],
                'unit_price': item['item_price'],
            }
            formatted_items.append(item_format)

        total = sum([i['unit_price'] * i['quantity'] for i in formatted_items])
        if total != amount:
            # If the total does not match the requested amount, log a warning
            logger.warning(f"PagSeguro: Sum of item prices ({total}) does not match amount ({amount} for order: {order_no}, formatted_items: {formatted_items})")
            formatted_items = [{
                'quantity': 1,
                'description': order_description,
                'unit_price': amount,
            }]
    else:
        formatted_items = [{
            'quantity': 1,
            'description': order_description,
            'unit_price': amount,
        }]

    payload = {
        "integration": {
            "reference": order_no,
            "notification_url": notification_url,
        },
        "order": {
            "currency": "BRL",
            "items": formatted_items,
        },
        "checkout": {
            "language": "en_US",
            "redirect_urls": {
                "success": return_url,
            }
        },
        "charge": {
            "country": "BR"
        },
        "payer": {
            "email": email,
            "person": {
                "name": name,
                "phone": {
                    "country_code": "55",
                    "number": PagSeguroTweak.format_brazil_phone(phone)
                }
            }
        }
    }

    try:
        response = requests.post(url=f"{settings.PAGSEGURO_API_URL}/v3/checkouts", headers=headers, json=payload)
        if response.status_code == 201:
            return { 'checkout_url': response.json().get('url') }
        else:
            logger.warning(f"PagSeguro create order failed, payload: {payload}.\nError: {response.text}")
            return response.json()
    except Exception as e:
        logger.exception(e)
        return None


def generate_indo_paypal_params(crm_id, membership, amount, currency, order_description,
                                   discount_code, email, phone, name,
                                   data_type='LEAD', price_reducing_code='', lead_source='',
                                   check_external_vouchers=[], combo=False, **kwargs):
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    session = PaypalIndoTweak.combine_info(crm_id, membership, name, phone, email, data_type,
                                              discount_code, price_reducing_code,
                                              lead_source)
    order_no = PaypalIndoTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.PAYPAL_VIETNAM_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         }
                                         )
    return_url = f"{settings.DOMAIN}/payment/thank-you/indo-paypal?order_no={order_no}"

    payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "amount": {
                    "currency_code": currency,
                    "value": amount
                },
                "invoice_id": order_no
            }
        ],
        "payment_source": {
            "paypal": {
                "experience_context": {
                    "payment_method_preference": "IMMEDIATE_PAYMENT_REQUIRED",
                    "brand_name": "ELSA Company Limited",
                    "locale": "vi-VN",
                    "landing_page": "LOGIN",
                    "user_action": "PAY_NOW",
                    "return_url": return_url,
                }
            }
        }
    }
    paypal_order_id = create_paypal_order(data=payload)

    return {
        'id': paypal_order_id
    }

def generate_sea_paypal_params(crm_id, membership, amount, currency, order_description,
                                   discount_code, email, phone, name,
                                   data_type='LEAD', price_reducing_code='', lead_source='',
                                   check_external_vouchers=[], combo=False, **kwargs):
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    session = PaypalSeaTweak.combine_info(crm_id, membership, name, phone, email, data_type,
                                              discount_code, price_reducing_code,
                                              lead_source)
    order_no = PaypalSeaTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.PAYPAL_VIETNAM_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         }
                                         )

    payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "amount": {
                    "currency_code": currency,
                    "value": amount
                },
                "invoice_id": order_no
            }
        ],
        "payment_source": {
            "paypal": {
                "experience_context": {
                    "payment_method_preference": "IMMEDIATE_PAYMENT_REQUIRED",
                    "brand_name": "ELSA Company Limited",
                    "locale": "vi-VN",
                    "landing_page": "LOGIN",
                    "user_action": "PAY_NOW",
                }
            }
        }
    }
    paypal_order_id = create_paypal_order(data=payload)

    return {
        'id': paypal_order_id
    }

def generate_hongkong_paypal_params(crm_id, membership, amount, currency, order_description,
                                   discount_code, email, phone, name,
                                   data_type='LEAD', price_reducing_code='', lead_source='',
                                   check_external_vouchers=[], combo=False, **kwargs):
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    session = PaypalHongkongTweak.combine_info(crm_id, membership, name, phone, email, data_type,
                                              discount_code, price_reducing_code,
                                              lead_source)
    order_no = PaypalHongkongTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": amount,
                                             "currency": currency,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.PAYPAL_VIETNAM_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         }
                                         )

    payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "amount": {
                    "currency_code": currency,
                    "value": amount
                },
                "invoice_id": order_no
            }
        ],
        "payment_source": {
            "paypal": {
                "experience_context": {
                    "payment_method_preference": "IMMEDIATE_PAYMENT_REQUIRED",
                    "brand_name": "ELSA Company Limited",
                    "locale": "vi-VN",
                    "landing_page": "LOGIN",
                    "user_action": "PAY_NOW",
                }
            }
        }
    }
    paypal_order_id = create_paypal_order(data=payload)

    return {
        'id': paypal_order_id
    }

def generate_momo_url(crm_id, membership, amount, order_description, discount_code, email, phone, name,
                      data_type='LEAD', price_reducing_code='', lead_source='', check_external_vouchers=[],
                      combo=False, **kwargs):
    _amount = int(amount) - sum([_['total_amount'] for _ in check_external_vouchers])
    _amount = max(int(_amount), 0)
    partner_code = settings.MOMO_PARTNER_CODE
    access_key = settings.MOMO_ACCESS_KEY
    serect_key = settings.MOMO_SECRET_KEY
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    return_url = f"{settings.DOMAIN}/payment/new-payment/thank-you/momo"
    notify_url = f"{settings.DOMAIN}/notify_momo"

    request_id = MomoTweak.combine_info(crm_id, membership, phone, email, discount_code, price_reducing_code, data_type,
                                        name,
                                        lead_source)
    order_id = MomoTweak.create_order_no(crm_id, session=request_id,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": _amount,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.MOMO_METHOD,
                                             "is_upgrade": is_upgrade,
                                             "user_id": user_id,
                                             "site_code": site_code,
                                         }
                                         )

    request_type = "captureMoMoWallet"
    extra_data = name.strip()
    raw_signature = "partnerCode=" + str(partner_code) + "&accessKey=" + str(access_key) + "&requestId=" + str(request_id) + "&amount=" \
                    + str(_amount) + "&orderId=" + str(order_id) + "&orderInfo=" + str(order_description) + "&returnUrl=" \
                    + str(return_url) + "&notifyUrl=" + str(notify_url) + "&extraData=" + str(extra_data)
    h = hmac.new(serect_key.encode(), raw_signature.encode(), hashlib.sha256)
    signature = h.hexdigest()
    body = {
        'partnerCode': str(partner_code),
        'accessKey': str(access_key),
        'requestId': str(request_id),
        'amount': str(_amount),
        'orderId': str(order_id),
        'orderInfo': str(order_description),
        'returnUrl': str(return_url),
        'notifyUrl': str(notify_url),
        'extraData': str(extra_data),
        'requestType': str(request_type),
        'signature': str(signature)
    }
    momo_endpoint = settings.MOMO_ENDPOINT
    response = requests.post(momo_endpoint, json=body)
    try:
        if not response.json().get('payUrl'):
            logger.warning(f'Momo API do not return pay url {response.text} body {body}')
    except:
        logger.warning(f'Momo API do not return json {response.text} body {body}')
    return json.loads(response.text)['payUrl']


def generate_postpaid_momo_url(crm_id, membership, amount, order_description, discount_code, email, phone, name,
                      data_type='LEAD', price_reducing_code='', lead_source='', check_external_vouchers=[],
                      combo=False, all_data={}):
    _amount = int(amount) - sum([_['total_amount'] for _ in check_external_vouchers])
    _amount = max(int(_amount), 0)
    partner_code = settings.MOMO_PARTNER_CODE
    access_key = settings.MOMO_ACCESS_KEY
    serect_key = settings.MOMO_SECRET_KEY

    return_url = f"{settings.DOMAIN}/payment/new-payment/thank-you/postpaid-momo"
    notify_url = f"{settings.DOMAIN}/payment/notify_postpaid_momo"

    session = MomoTweak.combine_info(crm_id, membership, phone, email, discount_code, price_reducing_code, data_type,
                                        name,
                                        lead_source)
    order_id = MomoTweak.create_order_no(crm_id, session=session,
                                         data={
                                             "crm_id": crm_id,
                                             "membership": membership,
                                             "name": name,
                                             "email": email,
                                             "phone": phone,
                                             "discount_code": discount_code,
                                             "price_reducing_code": price_reducing_code,
                                             "lead_source": lead_source,
                                             "amount": amount,
                                             "check_external_vouchers": check_external_vouchers,
                                             "actual_amount": _amount,
                                             "combo": combo,
                                             "data_type": data_type,
                                             "order_description": order_description,
                                             "method": settings.MOMO_POSTPAID_METHOD,
                                             "is_upgrade": all_data.get('is_upgrade', False),
                                             "user_id": all_data.get('user_id'),
                                             "site_code": all_data.get('site_code'),
                                         }
                                         )
    request_id = order_id
    request_type = "payWithVTS"
    extra_data = name.strip()
    raw_signature = "accessKey=" + str(access_key) + "&amount=" + str(_amount) + "&extraData=" + str(extra_data) + "&ipnUrl=" \
                    + str(notify_url) + "&orderId=" + str(order_id) + "&orderInfo=" + str(order_description) + "&partnerCode=" + str(partner_code)\
                    + "&redirectUrl=" + str(return_url) + "&requestId=" + str(request_id[:50]) + "&requestType=" + str(request_type)
    h = hmac.new(serect_key.encode(), raw_signature.encode(), hashlib.sha256)
    signature = h.hexdigest()
    body = {
        'partnerCode': str(partner_code),
        'accessKey': str(access_key),
        'requestId': str(request_id[:50]),
        'amount': _amount,
        'orderId': str(order_id),
        'orderInfo': str(order_description),
        'redirectUrl': str(return_url),
        'ipnUrl': str(notify_url),
        'extraData': str(extra_data),
        'requestType': str(request_type),
        'signature': str(signature),
        "userInfo": {
            "name": name,
            "phoneNumber": phone,
            "email": email,
        }
    }
    items = []
    if all_data and all_data.get('memberships') and all_data.get('dict_package_price_data'):
        memberships = all_data.get('memberships')
        dict_package_price_data = all_data.get('dict_package_price_data')
        for name in memberships:
            try:
                items.append({
                    "id": name,
                    "name": dict_package_price_data[name][0],
                    # "description": "",
                    # "category": "",
                    # "imageUrl":"",
                    # "manufacturer": "ELSA",
                    "price": dict_package_price_data[name][1] / memberships[name],
                    "quantity": memberships[name],
                    # "unit":"gói học",
                    "totalPrice": dict_package_price_data[name][1],
                    "currency": "VND",
                    # "taxAmount": 200
                })
            except:
                logger.warning('can not add item')
    if items:
        body["items"] = items
    momo_endpoint = settings.MOMO_POSTPAID_ENDPOINT
    response = requests.post(momo_endpoint, json=body)
    try:
        if not response.json().get('payUrl'):
            logger.warning(f'Momo Postpaid API do not return pay url {response.text} body {body}')
    except:
        logger.warning(f'Momo Postpaid API do not return json {response.text} body {body}')
    return json.loads(response.text)['payUrl']


def generate_payoo_order(amount, order_description, membership, name, phone, email, crm_id,
                         discount_code, price_reducing_code='', data_type='LEAD', lead_source='',
                         domain=settings.DOMAIN,
                         check_external_vouchers=[], combo=False, **kwargs):
    _amount = int(amount) - sum([_['total_amount'] for _ in check_external_vouchers])
    _amount = max(int(_amount), 0)
    order_description = urllib.parse.quote(order_description)
    shop_back_url = urllib.parse.quote(f'{settings.DOMAIN}/payment/new-payment/thank-you/payoo')
    notify_url = urllib.parse.quote(f'{settings.DOMAIN}/notify_payoo')
    today = timezone.now() + datetime.timedelta(hours=7)
    next_day = today + datetime.timedelta(days=2)
    order_ship_date = today.strftime('%d/%m/%Y')
    validity_time = next_day.strftime('%Y%m%d%H%M%S')
    session = PayooTweak.combine_info(crm_id, membership, phone, email, discount_code, price_reducing_code, data_type, name,
                                      lead_source)
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')

    order_no = PayooTweak.create_order_no(crm_id, session,
                                          data={
                                              "crm_id": crm_id,
                                              "membership": membership,
                                              "name": name,
                                              "email": email,
                                              "phone": phone,
                                              "discount_code": discount_code,
                                              "price_reducing_code": price_reducing_code,
                                              "lead_source": lead_source,
                                              "amount": amount,
                                              "check_external_vouchers": check_external_vouchers,
                                              "actual_amount": _amount,
                                              "combo": combo,
                                              "data_type": data_type,
                                              "order_description": order_description,
                                              "method": settings.PAYOO_METHOD,
                                              "is_upgrade": is_upgrade,
                                              "user_id": user_id,
                                              "site_code": site_code,
                                          })

    customer_info = '<customer>' \
                        '<name>' + str(name) + '</name>' \
                        '<phone>' + str(phone) + '</phone>' \
                        '<address></address>' \
                        '<email>' + str(email) + '</email>' \
                    '</customer>'

    xml_order = '<shops>' \
                    '<shop>' \
                        '<username>' + settings.PAYOO_USERNAME + '</username>' \
                        '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                        '<session>' + str(session) + '</session>' \
                        '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                        '<shop_domain>' + str(domain) + '</shop_domain>' \
                        '<shop_back_url>' + str(shop_back_url) + '</shop_back_url>' \
                        '<order_no>' + str(order_no) + '</order_no>' \
                        '<order_cash_amount>' + str(_amount) + '</order_cash_amount>' \
                        '<order_ship_date>' + str(order_ship_date) + '</order_ship_date>' \
                        '<order_ship_days>0</order_ship_days>' \
                        '<order_description>' + str(order_description) + '</order_description>' \
                        '<notify_url>' + str(notify_url) + '</notify_url>' \
                        '<validity_time>' + str(validity_time) + '</validity_time>' \
                        + str(customer_info) + \
                    '</shop>' \
                '</shops>'
    return xml_order


def generate_payoo_params(*args, **kwargs):
    order_for_payoo = generate_payoo_order(*args, **kwargs)

    payoo_key = settings.PAYOO_KEY.encode()
    payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
    return {
        'payoo_checksum': payoo_checksum,
        'order_for_payoo': order_for_payoo,
    }


def covert_time_delta(delta_minute='', delta_days=''):
    utc_now_delta = pytz.utc.localize(datetime.datetime.utcnow() + datetime.timedelta(days=delta_days, minutes=delta_minute))
    local_time_delta = utc_now_delta.astimezone(pytz.timezone("Asia/Ho_Chi_Minh"))
    return local_time_delta


def generate_payoo_qr(amount, order_description, membership, name, phone, email, crm_id, discount_code,
                      price_reducing_code='', data_type='LEAD', lead_source='',
                      domain=settings.DOMAIN,
                      check_external_vouchers=[], combo=False, **kwargs):
    _amount = int(amount) - sum([_['total_amount'] for _ in check_external_vouchers])
    _amount = max(int(_amount), 0)
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    message_code = {
        0: 'Thành công',
        -1: 'Tạo mã thất bại',
        2: 'Ví doanh nghiệp không đúng',
        83: 'Đơn hàng đã tồn tại',
        84: 'Thời gian giao hàng không đúng',
        85: 'Số tiền đơn hàng không hợp lệ',
        86: 'Hạn thanh toán không hợp lệ',
        1000: 'Lỗi hệ thống',
        1001: 'Thông tin API Credentials không đúng',
        1002: 'Chữ ký điện tử/ checksum không đúng',
        1003: 'Tham số truyền vào không đúng',
    }

    data = {
        "is_error": False,
        "message": "",
        "response": {}
    }
    headers = {
        'APIUsername': settings.API_USERNAME_PAYOO,
        'APIPassword': settings.API_PASSWORD_PAYOO,
        'APISignature': settings.API_SIGNATURE_PAYOO,
        'Content-Type': 'application/json'
    }

    payment_expire = covert_time_delta(30, 0).strftime('%Y%m%d%H%M%S')
    from_ship_date = covert_time_delta(0, 0).strftime('%d/%m/%Y')

    session = PayooTweak.combine_info(crm_id, membership, phone, email, discount_code, price_reducing_code, data_type, name,
                                      lead_source)
    order_no = PayooTweak.create_order_no(crm_id, session,
                                          data={
                                              "crm_id": crm_id,
                                              "membership": membership,
                                              "name": name,
                                              "email": email,
                                              "phone": phone,
                                              "discount_code": discount_code,
                                              "price_reducing_code": price_reducing_code,
                                              "lead_source": lead_source,
                                              "amount": amount,
                                              "check_external_vouchers": check_external_vouchers,
                                              "actual_amount": _amount,
                                              "combo": combo,
                                              "data_type": data_type,
                                              "order_description": order_description,
                                              "method": settings.PAYOO_METHOD,
                                              "is_upgrade": is_upgrade,
                                              "user_id": user_id,
                                              "site_code": site_code,
                                          })

    request_data = {
        "ShopID": settings.PAYOO_SHOP_ID,
        "OrderNo": order_no,
        "FromShipDate": from_ship_date,
        "ShipNumDay": 0,
        "Description": urllib.parse.quote_plus(f"Mã đơn hàng {crm_id} {order_description}"),
        "CyberCash": _amount,
        "PaymentExpireDate": payment_expire,
        "UserName": settings.PAYOO_USERNAME,
        "NotifyUrl": f'{settings.DOMAIN}/notify_payoo'
    }
    string_request = json.dumps(request_data)
    payoo_key = settings.PAYOO_KEY.encode()
    signature = hashlib.sha512(payoo_key + string_request.encode()).hexdigest()

    try:
        resp = requests.post(
            url=f"{settings.URL_PAYOO}/GetQRCode",
            headers=headers,
            json={
                "RequestData": string_request,
                "Signature": signature
            },
            verify=False
        )
    except Exception as e:
        logger.exception("Payoo QR code fetch API")
        data["is_error"] = True
        data["message"] = str(e)
        return data

    if resp.status_code != 200:
        logger.error(f"Payoo QR code error {resp.text}")
        data["is_error"] = True
        data["message"] = f"Something error status code: {resp.status_code} - response: {resp.text}"
        return data

    try:
        resp_json = json.loads(resp.text)
    except Exception as e:
        logger.exception("Payoo QR code parse json")
        data["is_error"] = True
        data["message"] = f"Parse QRCODE json {str(e)}"
        return data

    if not resp_json['ResponseData']:
        logger.exception(f"Parse QRCODE not response data")
        data["is_error"] = True
        data["message"] = f"Parse QRCODE not response data"
        return data

    response_data = json.loads(resp_json['ResponseData'])

    if response_data['ResponseCode'] != 0:
        logger.warning(f"{message_code.get(response_data['ResponseCode'], 'Something error')} - {json.dumps(response_data)}")
        data["is_error"] = True
        data["message"] = f"{message_code.get(response_data['ResponseCode'], 'Something error')} - {json.dumps(response_data)}"
        return data

    data['message'] = "Successfully"
    data['response'] = response_data
    return data


def generate_shopee_signature(request_json, key):
    return base64.b64encode(hmac.new(key.encode(), json.dumps(request_json).encode("utf-8"), hashlib.sha256).digest()).decode()


def generate_shopee_signature_check(body, key):
    return base64.b64encode(hmac.new(key.encode(), body, hashlib.sha256).digest()).decode()


def generate_redirect_shopee_signature(queystring, key):
    return base64.urlsafe_b64encode(hmac.new(key.encode(), queystring.encode("utf-8"), hashlib.sha256).digest()).decode()


def generate_shopee_qr(crm_id, membership, amount, order_info, discount_code, email, phone, name,
                      data_type='LEAD', price_reducing_code='', lead_source='',
                       check_external_vouchers=[], combo=False,  **kwargs):
    return generate_shopee_payment(crm_id, membership, amount, order_info, discount_code, email, phone, name,
                      data_type=data_type, price_reducing_code=price_reducing_code, lead_source=lead_source,
                                   method='qr', check_external_vouchers=check_external_vouchers, combo=combo, **kwargs)


def generate_shopee_mobile(crm_id, membership, amount, order_info, discount_code, email, phone, name,
                      data_type='LEAD', price_reducing_code='', lead_source='',
                           check_external_vouchers=[], combo=False, **kwargs):
    return generate_shopee_payment(crm_id, membership, amount, order_info, discount_code, email, phone, name,
                      data_type=data_type, price_reducing_code=price_reducing_code, lead_source=lead_source,
                                   method='mobile', check_external_vouchers=check_external_vouchers, combo=combo, **kwargs)


def get_shopee_pay_status(order_no, amount, method="qr"):
    """
    return status:
    2: processing
    3: successful
    4: failed
    """
    amount_order = max(int(float(amount)), 0) * 100
    request_data = {
        "request_id": order_no,
        "amount": amount_order,
        "currency": "VND",
        "merchant_ext_id": settings.SHOPEE_MERCHANT_EXT_ID,
        "store_ext_id": settings.SHOPEE_STORE_EXT_ID,
        "reference_id": order_no,
        "transaction_type": 13,
    }
    headers = {
        'X-Airpay-ClientId': settings.SHOPEE_CLIENT_ID_WEB if method == 'qr' else settings.SHOPEE_CLIENT_ID_APP,
        'X-Airpay-Req-H': generate_shopee_signature(request_data,
                                                    settings.SHOPEE_SECRET_KEY_WEB if method == 'qr'
                                                    else settings.SHOPEE_SECRET_KEY_APP),
    }
    try:
        url = f"{settings.SHOPEE_PAYMENT_URL}/v3/merchant-host/transaction/check"
        resp = requests.post(
            url=url,
            headers=headers,
            json=request_data,
            verify=False
        )
        return resp.json()
    except Exception as e:
        return {}


def generate_shopee_payment(crm_id, membership, amount, order_description, discount_code, email, phone, name,
                            data_type='LEAD', price_reducing_code='', lead_source='', method='qr',
                            check_external_vouchers=[], combo=False, **kwargs):
    _amount = int(amount) - sum([_['total_amount'] for _ in check_external_vouchers])
    promo_ids = []
    original_price = kwargs.get('original_price', amount)
    is_upgrade = kwargs.get('is_upgrade', False)
    user_id = kwargs.get('user_id', '')
    site_code = kwargs.get('site_code', '')
    amount_order = max(int(_amount), 0) * 100
    message_code = {
        0: 'Thành công',
        -2: 'Máy chủ bị ngắt kết nối',
        -1: 'Tạo mã thất bại',
        1: 'Thông tin không hợp lệ',
        2: 'Không được phép',
        4: 'Không tìm thấy cửa hàng',
        7: 'Số tiền đơn hàng không hợp lệ',
        11: 'Trùng đơn hàng',
        305: 'Nhà bán hàng không hợp lệ',
        1002: 'Hệ thống đang bảo trì',
        1003: 'Tham số truyền vào không đúng',
    }

    data = {
        "is_error": False,
        "message": "",
        "response": {}
    }

    session = ShopeeTweak.combine_info(crm_id, membership, phone, email, discount_code,
                                      price_reducing_code, data_type,
                                      name, lead_source)
    order_no = ShopeeTweak.create_order_no(crm_id, session,
                                          data={
                                              "crm_id": crm_id,
                                              "membership": membership,
                                              "name": name,
                                              "email": email,
                                              "phone": phone,
                                              "discount_code": discount_code,
                                              "price_reducing_code": price_reducing_code,
                                              "lead_source": lead_source,
                                              "amount": amount,
                                              "check_external_vouchers": check_external_vouchers,
                                              "actual_amount": _amount,
                                              "combo": combo,
                                              "data_type": data_type,
                                              "order_description": order_description,
                                              "method": settings.SHOPEE_METHOD,
                                              "is_upgrade": is_upgrade,
                                              "user_id": user_id,
                                              "site_code": site_code,
                                          })
    mobile_params = {}
    if method == 'mobile':
        mobile_params = {
            'platform_type': 'mweb',
            'return_url': f'{settings.DOMAIN}/payment/thank-you/shopee'
        }
    request_data = {
        "request_id": order_no,
        "amount": amount_order,
        "currency": "VND",
        "merchant_ext_id": settings.SHOPEE_MERCHANT_EXT_ID,
        "store_ext_id": settings.SHOPEE_STORE_EXT_ID,
        "payment_reference_id": order_no,
        # "expiry_time": "",  #  default 20p
        # "terminal_id": "",
        "additional_info": json.dumps({
            "field1": method,
            "field2": email,
            "field3": order_description
        }),
        **mobile_params,
    }

    if _amount < int(original_price):
        if price_reducing_code:
            promo_ids.append(price_reducing_code)
        if len(check_external_vouchers):
            promo_ids += check_external_vouchers

    if len(promo_ids) == 0:
        if " and " not in membership and lead_source == "VNCO_SHOPEEPAY":
            for package_name in settings.SHOPEE_PROMO_PACKAGES_ALLOWED:
                if package_name in membership:
                    if "one_year_credit_premium" in membership:
                        request_data["promo_ids"] = "PRE_1Y"
                    elif "one_month_credit_premium" in membership:
                        request_data["promo_ids"] = "PRE_1M"
                    break

    headers = {
        'X-Airpay-ClientId': settings.SHOPEE_CLIENT_ID_WEB if method == 'qr' else settings.SHOPEE_CLIENT_ID_APP,
        'X-Airpay-Req-H': generate_shopee_signature(request_data,
                                                    settings.SHOPEE_SECRET_KEY_WEB if method == 'qr'
                                                    else settings.SHOPEE_SECRET_KEY_APP),
    }
    logger.info(f"shopeepay request: {request_data}")
    try:
        if method == 'qr':
            url = f"{settings.SHOPEE_PAYMENT_URL}/v3/merchant-host/qr/create"
        else:
            url = f"{settings.SHOPEE_PAYMENT_URL}/v3/merchant-host/order/create"
        resp = requests.post(
            url=url,
            headers=headers,
            json=request_data,
            verify=False
        )
    except Exception as e:
        logger.exception("Shopee QR/code fetch API")
        data["is_error"] = True
        data["message"] = str(e)
        return data

    if resp.status_code != 200:
        logger.exception(f"Shopee QR code error status code {resp.status_code}")
        data["is_error"] = True
        data["message"] = f"Something error status code: {resp.status_code} - response: {resp.text}"
        return data

    try:
        response_data = json.loads(resp.text)
    except Exception as e:
        logger.exception(resp.text)
        data["is_error"] = True
        data["message"] = f"Can not parse the response {resp.text}"
        return data

    if response_data["errcode"] != 0:
        logger.warning(f" Shopee QR creating fail - {resp.text}")
        data["is_error"] = True
        data["message"] = response_data.get("debug_msg", resp.text)
        return data

    data['message'] = "Successfully"
    data['response'] = response_data
    if method == 'qr':
        q = f'amount={amount}&client_id={settings.SHOPEE_CLIENT_ID_WEB}&reference_id={order_no}&result_code=100'
        q = f'{q}&signature={generate_redirect_shopee_signature(q, settings.SHOPEE_SECRET_KEY_WEB)}'
        data['q'] = base64.b64encode(q.encode()).decode()
        data['amount'] = amount
    return data


def get_mojo_client():
    _ = dict(api_key=settings.MOJO_API_KEY,
             auth_token=settings.MOJO_AUTH_TOKEN)
    if settings.ENVIRON in ['DEV', 'STG']:
        _.update(endpoint='https://test.instamojo.com/api/1.1/')
    return Instamojo(**_)


def get_mojo_payment(request_id):
    api = get_mojo_client()
    return api.payment_request_status(request_id)


def generate_mojo_url(crm_id, membership, amount, order_info, discount_code, email, phone, name,
                      data_type='LEAD', price_reducing_code='', lead_source=''):
    amount = max(float(amount), 0)

    return_url = f"{settings.DOMAIN}/payment/new-payment/thank-you/mojo"
    notify_url = f"{settings.DOMAIN}/payment/notify_mojo"

    api = get_mojo_client()
    response = api.payment_request_create(
        amount=amount,
        purpose=order_info,
        send_email=True if email else False,
        email=email,
        buyer_name=name,
        redirect_url=return_url,
        webhook=notify_url,
        allow_repeated_payments=False
    )
    order_id = response['payment_request']['id']  # saving? (order_id, membership?)
    request_id = MojoTweak.combine_info(crm_id, membership, phone, email, discount_code,
                                        price_reducing_code, data_type,
                                        name, lead_source)

    order_no = MojoTweak.create_order_no(order_id, session=request_id, )
    # using new table?
    return response['payment_request']['longurl']


def get_xendit_client():
    x = xendit.Xendit(api_key=settings.XENDIT_API_KEY)
    return x.Invoice


def get_xendit_payment(invoice_id):
    Invoice = get_xendit_client()
    return Invoice.get(
        invoice_id=invoice_id,
    ).__dict__


def generate_xendit_url(crm_id, membership, amount, order_info, discount_code, email, phone, name,
                        data_type='LEAD', price_reducing_code='', lead_source=''):
    amount = max(float(amount), 0)

    return_url = f"{settings.DOMAIN}/payment/new-payment/thank-you/xendit?crm_id={crm_id}"
    notify_url = f"{settings.DOMAIN}/payment/notify_xendit"
    # failure_redirect_url= f"{settings.DOMAIN}/payment/xendit-failure?crm_id={crm_id}"

    Invoice = get_xendit_client()
    invoice = Invoice.create(
        external_id=crm_id,
        amount=amount,
        payer_email=email,
        description=order_info,
        should_send_email=True if email else False,  # email the customer when an invoice is created, paid, or expired
        success_redirect_url=return_url,
        # failure_redirect_url=failure_redirect_url,
        # invoice_duration=86400, # seconds
        # reminder_time_unit='hours',
        # reminder_time=8,  # Signifies when a reminder notification will be sent before the invoice expires.
    )
    # print(invoice)
    order_id = invoice.id  # saving? (order_id, membership?)
    # crm_id = invoice['external_id']
    request_id = XenditTweak.combine_info(order_id, membership, phone, email, discount_code,
                                          price_reducing_code, data_type,
                                          name, lead_source)

    order_no = XenditTweak.create_order_no(crm_id, session=request_id, )
    # using new table?
    return invoice.invoice_url


def generate_stripe_sub_order(amount_order, order_description, membership, name, phone, email, crm_id,
                              discount_code, price_reducing_code='', data_type='LEAD', lead_source='',
                              extra_info={}):
    order_id = crm_id  # generate
    request_id = StripeSubTweak.combine_info(membership, phone, email, discount_code,
                                             price_reducing_code, data_type,
                                             name, lead_source)
    order_no = StripeSubTweak.get_order_id_by_session(request_id)
    if order_no is not None:
        return order_no

    data = {
        "crm_id": crm_id,
        "membership": membership,
        "name": name,
        "email": email,
        "phone": phone,
        "discount_code": discount_code,
        "price_reducing_code": price_reducing_code,
        "lead_source": lead_source,
        "amount": amount_order,
        "actual_amount": amount_order,
        "data_type": data_type,
        "order_description": order_description,
        "method": settings.STRIPESUB_METHOD,
        **extra_info
    }
    StripeSubTweak.create_order_no(order_id, session=request_id, data=data)

    return order_id


def generate_stripe_onetime_order(amount_order, order_description, membership, name, phone, email, crm_id,
                              discount_code, currency, price_reducing_code='', data_type='LEAD', lead_source='',
                              extra_info={}):
    session = StripeOnetimeTweak.combine_info(membership,
                                              phone,
                                              email,
                                              discount_code,
                                              price_reducing_code,
                                              data_type,
                                              name,
                                              str(amount_order),
                                              currency,
                                              lead_source)
    order_id = StripeOnetimeTweak.get_order_id_by_session(session)
    if order_id is not None:
        return order_id

    data = {
        "crm_id": crm_id,
        "membership": membership,
        "name": name,
        "email": email,
        "phone": phone,
        "discount_code": discount_code,
        "price_reducing_code": "",
        "lead_source": lead_source,
        "amount": amount_order,
        "actual_amount": amount_order,
        "data_type": data_type,
        "order_description": order_description,
        "method": settings.STRIPESUB_METHOD,
        **extra_info
    }
    order_no = StripeOnetimeTweak.create_order_no(crm_id,
                                                  session=session,
                                                  data=data)

    return order_no


def get_stripe_token(amount_order, currency):
    payload = {
        "amount": amount_order,
        "currency": currency,
        "ts": int(time.time())
    }

    signature = hmac.new(settings.VOUCHER_SECRET_KEY.encode(),
                         json.dumps(payload).encode(), hashlib.sha256).hexdigest()

    headers = {
        'Content-Type': 'application/json',
        'Accept-Charset': 'UTF-8',
        'Elsa-Access': settings.VOUCHER_ELSA_ACCESS,
        'Elsa-Signature': signature
    }

    data = {
        "is_error": False,
        "message": "",
        "response": {}
    }
    url = settings.PAYMENT_URL + '/internal/payment-intent'

    try:
        resp = requests.post(url, headers=headers, json=payload)
        print(f'[get_stripe_token] {vars(resp)}')
    except Exception as e:
        logger.exception(f"Call Create Payment Intent Token Error {str(e)}")
        data["is_error"] = True
        data["message"] = str(e)
        return data

    if resp.status_code != 200:
        logger.exception(f"Call Create Payment Intent Token Error with status code {resp.status_code}")
        data["is_error"] = True
        data["message"] = f"Something error status code: {resp.status_code} - response: {resp.text}"
        return data

    try:
        resp_json = json.loads(resp.text)
    except Exception as e:
        logger.exception(f"Payment Intent Token parse json is wrong {str(e)}")
        data["is_error"] = True
        data["message"] = f"Parse Payment Intent Token json is wrong {str(e)}"
        return data

    data['message'] = "Successfully"
    data['response'] = resp_json
    return data


def get_stripe_payment_detail(p_id):
    data = {
        "is_error": False,
        "message": "",
        "response": {}
    }
    url = f'{settings.PAYMENT_URL}/payments/payment/{urllib.parse.quote_plus(p_id)}'

    try:
        resp = requests.get(url)
        print(f'[get_stripe_payment_detail] {vars(resp)}')
    except Exception as e:
        logger.exception(f"Call Create Payment Intent Token Error {str(e)}")
        data["is_error"] = True
        data["message"] = str(e)
        return data

    if resp.status_code != 200:
        logger.exception(f"Call Get Payment Detail {p_id} Error with status code {resp.status_code}")
        data["is_error"] = True
        data["message"] = f"Something error status code: {resp.status_code} - response: {resp.text}"
        return data

    try:
        resp_json = json.loads(resp.text)
    except Exception as e:
        logger.exception(f"Payment Intent Token parse json is wrong {str(e)}")
        data["is_error"] = True
        data["message"] = f"Parse Payment Intent Token json is wrong {str(e)}"
        return data

    data['message'] = "Successfully"
    data['response'] = resp_json
    return data


def voucher_auto_redeem(prefix, membership, user_id, price, product_type, is_upgrade, site_code, discount, **kwargs):
    payload = {
        "quantity": 1,
        "prefix": prefix.replace("-", "").replace("_", ""),
        "product_type": product_type,
        "item_id": membership,
        "usages": 1,
        "allow_multiple": False,
        "allow_b2b_trial": False,
        "expire_at": "3000-01-01",
        "price": float(price),
        "discount": str(discount),
        "only_new_users": False,
        "only_free_users": False,
        "prevent_multiple_free": False,
        "topic_id": "",
        "store": "elsa-voucher",
        "user_id": user_id,
        "upgrade": is_upgrade,
        "ts": int(time.time()),
        "metadata": {
            "sale_channel": site_code,
            "site_code": site_code,
        }
    }
    if kwargs.get('payment_channel'):
        payload['metadata']['payment_channel'] = kwargs.get('payment_channel')
    if is_upgrade:
        payload['store'] = 'voucher'

    signature = hmac.new(settings.VOUCHER_SECRET_KEY.encode(),
                         json.dumps(payload).encode(), hashlib.sha256).hexdigest()

    headers = {
        'Content-Type': 'application/json',
        'Accept-Charset': 'UTF-8',
        'Elsa-Access': settings.VOUCHER_ELSA_ACCESS,
        'Elsa-Signature': signature
    }

    data = {
        "is_error": False,
        "message": "",
        "response": {}
    }
    print(f"auto redeem payload: {payload}")

    url = settings.NEW_VOUCHER_CREATION_URL + '/auto-redeem'

    try:
        resp = requests.post(url, headers=headers, json=payload)
        print(f'[voucher_auto_redeem] {vars(resp)}')
    except Exception as e:
        logger.exception(f"Call Voucher Auto Redeem Error {str(e)}")
        data["is_error"] = True
        data["message"] = str(e)
        return data

    if resp.status_code != 201:
        logger.exception(f"Call Voucher Auto Redeem with status code {resp.status_code}")
        data["is_error"] = True
        data["message"] = f"Something error status code: {resp.status_code} - response: {resp.text}"
        return data

    try:
        resp_json = json.loads(resp.text)
    except Exception as e:
        logger.exception(f"Voucher Auto Redeem parse json is wrong {str(e)}")
        data["is_error"] = True
        data["message"] = f"Voucher Auto Redeem json is wrong {str(e)}"
        return data

    data['message'] = "Successfully"
    data['response'] = resp_json
    return data


def get_payment_product(code, product_types=None):
    # TODO: using both event-base + time-base to reduce number of call -  cache the result for 15s
    data = {
        'ts': int(time.time()),
        'codes': code,
        # 'product_types': 'premium,elsa_pro'
    }
    if product_types:
        data['product_types'] = product_types

    query = urllib.parse.urlencode(data)
    signature = str(hmac.new(settings.VOUCHER_SECRET_KEY.encode(), str(query).encode(), hashlib.sha256).hexdigest())
    headers = {
        "Content-Type": "application/json",
        "Elsa-Signature": signature,
        "Elsa-Access": settings.VOUCHER_ELSA_ACCESS
    }
    try:
        response = requests.get(f'{settings.PAYMENT_URL}/payments/products?{query}', headers=headers, timeout=(4, 6))
        # connect timeout = 4, wait response = 6
        status_code = response.status_code
        if status_code == 404:
            logger.error(f"Discount Code {code} not found on Payment server")
        elif status_code != 200:
            logger.error(f"Call payment server to get products {status_code} {response.text}")
        return {'status_code': status_code, 'content': response.content}
    except:
        # TODO: using cache data
        logger.exception('Call payment server to get products')
        return {'status_code': 500, 'content': '{}'}


def base64url_encode(input: bytes):
    return base64.urlsafe_b64encode(input).decode('utf-8').replace('=', '')


def jwt_encode(api_sec, header, payload):
    segments = []

    json_header = json.dumps(header, separators=(",", ":")).encode()
    json_payload = json.dumps(payload, separators=(",", ":")).encode()

    segments.append(base64url_encode(json_header))
    segments.append(base64url_encode(json_payload))

    signing_input = ".".join(segments).encode()
    key = api_sec.encode()
    signature = hmac.new(key, signing_input, hashlib.sha256).digest()

    segments.append(base64url_encode(signature))

    encoded_string = ".".join(segments)

    return encoded_string
