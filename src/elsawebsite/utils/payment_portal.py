import base64
import hashlib
import hmac
import json
import logging
import urllib.parse
import datetime
import uuid
from django.utils import timezone
import pytz
import requests
from payoo.models import PayooOrder
from elsawebsite import settings
logger = logging.getLogger('logdna')

__all__ = ['generate_momo_url', 'generate_payoo_order', 'generate_payoo_params', 'PayooTweak', 'MomoTweak']


class Tweak:
    @staticmethod
    def sign(raw_sign):
        return raw_sign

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


class MomoTweak(Tweak):
    @staticmethod
    def sign(raw_sign):
        secret_key = settings.MOMO_SECRET_KEY
        h = hmac.new(secret_key.encode(), raw_sign.encode(), hashlib.sha256)
        signature = h.hexdigest()
        return signature

    @staticmethod
    def create_order_no(crm_id):
        return f'{crm_id}_END_ORDER_NO_{str(uuid.uuid4())[:8]}'

    @staticmethod
    def get_user_info(order_no):
        _ = order_no.split('_END_ORDER_NO_')
        crm_id = _[0]
        return crm_id


class PayooTweak(Tweak):
    """
    manage the pair of `create_order_no - get_user_info`
    the past simple-version is  order_no = crm_id
    new version bind session into order_no
    """

    @staticmethod
    def sign(raw_sign):
        return hashlib.sha512(raw_sign.encode()).hexdigest()

    @staticmethod
    def create_order_no(crm_id, session=''):
        # TODO: optimize update or create
        try:
            payoo_order = PayooOrder.get(crm_id)
            if not payoo_order:
                payoo_order = PayooOrder(order_no=crm_id,
                                         session=session)
                payoo_order.save()
            else:
                payoo_order.session = session
                payoo_order.save()
        except:
            logger.exception('PayooTweak save session')
        # return f'{crm_id}_END_ORDER_NO_{session}'
        return crm_id

    @staticmethod
    def get_user_info(order_no):
        _ = order_no.split('_END_ORDER_NO_')
        crm_id = _[0]
        if len(_) > 1:
            session = _[1]
        else:
            session = PayooTweak.get_order_session(crm_id)
        return crm_id, session

    @staticmethod
    def get_order_session(crm_id):
        try:
            payoo_order = PayooOrder.get(crm_id)
            return payoo_order.session
        except:
            return ''


class PayPalTweak(PayooTweak):
    paypal_sign = 'PAYPAL_'

    @staticmethod
    def sign(raw_sign):
        secret_key = settings.SECRET_KEY
        h = hmac.new(secret_key.encode(), raw_sign.encode(), hashlib.sha256)
        signature = h.hexdigest()
        return signature

    @staticmethod
    def create_order_no(crm_id, session=''):
        order_no = f'{PayPalTweak.paypal_sign}{crm_id}'
        try:
            # TODO: optimize update or create
            payal_order = PayooOrder.get(order_no)
            if not payal_order:
                payoo_order = PayooOrder(order_no=order_no,
                                         session=session)
                payoo_order.save()
            else:
                payal_order.session = session
                payal_order.save()
        except:
            logger.exception('PayPalTweak save session')
        # return f'{crm_id}_END_ORDER_NO_{session}'
        return order_no

    @staticmethod
    def get_user_info(order_no):
        _ = order_no.split('_END_ORDER_NO_')
        paypal_crm_id = _[0]
        if paypal_crm_id.startswith(PayPalTweak.paypal_sign):
            crm_id = paypal_crm_id[len(PayPalTweak.paypal_sign):]
        else:
            crm_id = paypal_crm_id
        if len(_) > 1:
            session = _[1]
        else:
            session = PayooTweak.get_order_session(paypal_crm_id)
        return crm_id, session


def generate_momo_url(crm_id, membership, amount, order_info, discount_code, email, phone, name,
                      data_type='LEAD', price_reducing_code=''):
    amount = max(int(amount), 0)
    partner_code = settings.MOMO_PARTNER_CODE
    access_key = settings.MOMO_ACCESS_KEY
    serect_key = settings.MOMO_SECRET_KEY

    return_url = "https://elsaspeak.com/new-payment/thank-you/momo"
    notify_url = "https://elsaspeak.com/notify_momo"
    order_id = MomoTweak.create_order_no(crm_id)
    request_id = MomoTweak.combine_info(membership, phone, email, discount_code, price_reducing_code, data_type)

    request_type = "captureMoMoWallet"
    extra_data = name.strip()
    raw_signature = "partnerCode=" + str(partner_code) + "&accessKey=" + str(access_key) + "&requestId=" + str(request_id) + "&amount="\
                   + str(amount) + "&orderId=" + str(order_id) + "&orderInfo=" + str(order_info) + "&returnUrl=" \
                   + str(return_url) + "&notifyUrl=" + str(notify_url) + "&extraData=" + str(extra_data)
    # logger.info(f'To debug name has ending space character :: crm_id: {crm_id} name: {extra_data}, raw_signature: {raw_signature}')
    h = hmac.new(serect_key.encode(), raw_signature.encode(), hashlib.sha256)
    signature = h.hexdigest()
    body = {
        'partnerCode': str(partner_code),
        'accessKey': str(access_key),
        'requestId': str(request_id),
        'amount': str(amount),
        'orderId': str(order_id),
        'orderInfo': str(order_info),
        'returnUrl': str(return_url),
        'notifyUrl': str(notify_url),
        'extraData': str(extra_data),
        'requestType': str(request_type),
        'signature': str(signature)
    }
    momo_endpoint = settings.MOMO_ENDPOINT
    response = requests.post(momo_endpoint, json=body)
    # print(response.text)
    return json.loads(response.text)['payUrl']


def generate_payoo_order(amount_order, order_description, membership, name, phone, email, crm_id,
                             discount_code, price_reducing_code='', data_type='LEAD', domain='https://elsaspeak.com'):
    amount_order = max(int(amount_order), 0)
    order_description = urllib.parse.quote(order_description)
    shop_back_url = urllib.parse.quote(f'http://elsaspeak.com/new-payment/thank-you/payoo')
    notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
    today = timezone.now()
    next_day = today + datetime.timedelta(days=2)
    order_ship_date = today.strftime('%d/%m/%Y')
    validity_time = next_day.strftime('%Y%m%d%H%M%S')
    session = PayooTweak.combine_info(membership, phone, email, discount_code, price_reducing_code, data_type, name)
    order_no = PayooTweak.create_order_no(crm_id, session)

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
                                                                                              '<order_no>' + str(
        order_no) + '</order_no>' \
                    '<order_cash_amount>' + str(amount_order) + '</order_cash_amount>' \
                                                           '<order_ship_date>' + str(order_ship_date) + '</order_ship_date>' \
                                                                                                   '<order_ship_days>0</order_ship_days>' \
                                                                                                   '<order_description>' + str(order_description) + '</order_description>' \
                                                                                                                                               '<notify_url>' + str(notify_url) + '</notify_url>' \
                                                                                                                                                                             '<validity_time>' + str(validity_time) + '</validity_time>' \
                + str(customer_info) + \
                '</shop>' \
                '</shops>'
    return xml_order

# def generate_payoo_order(amount_order, order_description, membership, name, phone, email, order_no, lead_source,
#                          domain='https://elsaspeak.com'):
#     order_description = urllib.parse.quote(order_description)
#     shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
#     notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
#     today = timezone.now()
#     next_day = today + datetime.timedelta(days=2)
#     order_ship_date = today.strftime('%d/%m/%Y')
#     validity_time = next_day.strftime('%Y%m%d%H%M%S')
#     session = '%s__%s__%s__%s__LEAD' % (membership, phone, email, lead_source)
#
#     session = base64.b64encode(session.encode('utf-8')).decode("utf-8")
#
#     customer_info = f'''
#             <customer>
#             <name>{name}</name>
#             <phone>{phone}</phone>
#             <address></address>
#             <email>{email}</email>
#             </customer>'''
#     xml_order = f'''
#     <shops>
#         <shop>
#             <username>{settings.PAYOO_USERNAME}</username>
#             <shop_id>{settings.PAYOO_SHOP_ID}</shop_id>
#             <session>{session}</session>
#             <shop_title>{settings.SHOP_TITLE}</shop_title>
#             <shop_domain>{domain}</shop_domain>
#             <shop_back_url>{shop_back_url}</shop_back_url>
#             <order_no>{str(order_no)}</order_no>
#             <order_cash_amount>{amount_order}</order_cash_amount>
#             <order_ship_date>{order_ship_date}</order_ship_date>
#             <order_ship_days>0</order_ship_days>
#             <order_description>{order_description}</order_description>
#             <notify_url>{notify_url}</notify_url>
#             <validity_time>{validity_time}</validity_time>
#             {customer_info}
#         </shop>
#     </shops>'''
#     return xml_order


def generate_payoo_params(amount_order, order_description, membership, name, phone, email, crm_id, discount_code,
                          price_reducing_code='', data_type='LEAD',
                          domain='https://elsaspeak.com'):
    order_for_payoo = generate_payoo_order(amount_order, order_description, membership,
                                           name, phone, email, crm_id, discount_code,
                                           price_reducing_code=price_reducing_code, data_type=data_type, domain=domain)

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

def generate_payoo_qr(amount_order, order_description, membership, name, phone, email, crm_id, discount_code,
                          price_reducing_code='', data_type='LEAD',
                          domain='https://elsaspeak.com'):
    message_code = {
        0 : 'Thành công',
        -1: 'Tạo mã thất bại',
        2 : 'Ví doanh nghiệp không đúng',
        83: 'Đơn hàng đã tồn tại',
        84: 'Thời gian giao hàng không đúng',
        85: 'Số tiền đơn hàng không hợp lệ',
        86: 'Hạn thanh toán không hợp lệ', 
        1000: 'Lỗi hệ thống',
        1001: 'Thông tin API Credentials không đúng',
        1002: 'Chữ ký điện tử/ checksum không đúng',
        1003:'Tham số truyền vào không đúng',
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
   
    payment_expire = covert_time_delta(10, 0).strftime('%Y%m%d%H%M%S')
    from_ship_date = covert_time_delta(0, 7).strftime('%d/%m/%Y')

    session = PayooTweak.combine_info(membership, phone, email, discount_code, price_reducing_code, data_type, name)
    order_no = PayooTweak.create_order_no(crm_id, session)

    request_data = {
		"ShopID": settings.PAYOO_SHOP_ID,
		"OrderNo": order_no,
		"FromShipDate": from_ship_date,
		"ShipNumDay": 7,
		"Description": urllib.parse.quote_plus(f"Mã đơn hàng {crm_id} {order_description}"),
		"CyberCash": amount_order,
		"PaymentExpireDate": payment_expire,
		"UserName": settings.PAYOO_USERNAME,
		"NotifyUrl": domain
    }
    string_request = json.dumps(request_data)
    
    payoo_key = settings.PAYOO_KEY.encode()
    signature = hashlib.sha512(payoo_key + string_request.encode()).hexdigest()

    try:
        resp = requests.post(
            url=f"{settings.URL_PAYOO}/GetQRCode",
            headers=headers,
            json= {
                "RequestData": string_request,
                "Signature": signature
            } ,
            verify=False
        )
    except Exception as e:
        logger.exception(f"Payoo QR code fetch API {str(e)}")
        data["is_error"] = True
        data["message"] = str(e)
        return data

    if resp.status_code != 200:
        logger.exception(f"Payoo QR code error status code {resp.status_code}")
        data["is_error"] = True
        data["message"] = f"Something error status code: {resp.status_code} - response: {resp.text}"
        return data
        
    try:
        resp_json = json.loads(resp.text)
    except Exception as e:
        logger.exception(f"Payoo QR code parse json is wrong {str(e)}")
        data["is_error"] = True
        data["message"] = f"Parse QRCODE json is wrong {str(e)}"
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

    
        