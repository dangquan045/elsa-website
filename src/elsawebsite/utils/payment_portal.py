import base64
import hashlib
import hmac
import json
import urllib.parse
import datetime
from django.utils import timezone
import requests
from payoo.models import PayooOrder
from elsawebsite import settings

__all__ = ['generate_momo_url', 'generate_payoo_order', 'generate_payoo_params', 'get_order_session']


def generate_momo_url(order_id, membership, amount, order_info, discount_code, email, phone, name,
                      data_type='LEAD', price_reducing_code=''):
    partner_code = settings.MOMO_PARTNER_CODE
    access_key = settings.MOMO_ACCESS_KEY
    serect_key = settings.MOMO_SECRET_KEY

    return_url = "https://elsaspeak.com/new-payment/thank-you/momo"
    notify_url = "https://elsaspeak.com/notify_momo"

    request_id = '%s__%s__%s__%s__%s__%s' % (membership, phone, email, discount_code, price_reducing_code, data_type)
    request_id = base64.b64encode(request_id.encode('utf-8')).decode("utf-8")
    request_type = "captureMoMoWallet"
    extra_data = name
    raw_signature = "partnerCode=" + partner_code + "&accessKey=" + access_key + "&requestId=" + request_id + "&amount="\
                   + amount + "&orderId=" + order_id + "&orderInfo=" + order_info + "&returnUrl=" \
                   + return_url + "&notifyUrl=" + notify_url + "&extraData=" + extra_data
    h = hmac.new(serect_key.encode(), raw_signature.encode(), hashlib.sha256)
    signature = h.hexdigest()
    body = {
        'partnerCode': partner_code,
        'accessKey': access_key,
        'requestId': request_id,
        'amount': amount,
        'orderId': order_id,
        'orderInfo': order_info,
        'returnUrl': return_url,
        'notifyUrl': notify_url,
        'extraData': extra_data,
        'requestType': request_type,
        'signature': signature
    }
    momo_endpoint = settings.MOMO_ENDPOINT
    response = requests.post(momo_endpoint, json=body)
    # print(response.text)
    return json.loads(response.text)['payUrl']


def get_order_session(order_no):
    try:
        payoo_order = PayooOrder.get(order_no)
        return payoo_order.session
    except:
        return ''


def generate_payoo_order(amount_order, order_description, membership, name, phone, email, order_no,
                             lead_source, price_reducing_code='', data_type='LEAD', domain='https://elsaspeak.com'):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote(f'http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = f'{membership}__{phone}__{email}__{lead_source}__{price_reducing_code}__{data_type}__{name}'

        session = base64.b64encode(session.encode('utf-8'))
        try:
            payoo_order = PayooOrder.get(order_no)
            if not payoo_order:
                payoo_order = PayooOrder(order_no=order_no,
                                         session=session)
                payoo_order.save()
            else:
                payoo_order.session = session
                payoo_order.save()
        except:
            pass
        order_no = f'{order_no}_END_ORDER_NO_{session}'
        customer_info = '<customer>' \
                        '<name>' + name + '</name>' \
                                          '<phone>' + phone + '</phone>' \
                                                              '<address></address>' \
                                                              '<email>' + email + '</email>' \
                                                                                  '</customer>'

        xml_order = '<shops>' \
                    '<shop>' \
                    '<username>' + settings.PAYOO_USERNAME + '</username>' \
                                                             '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                                                                                                    '<session>' + session.decode(
            "utf-8") + '</session>' \
                       '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                                                              '<shop_domain>' + domain + '</shop_domain>' \
                                                              '<shop_back_url>' + shop_back_url + '</shop_back_url>' \
                                                                                                  '<order_no>' + str(
            order_no) + '</order_no>' \
                        '<order_cash_amount>' + amount_order + '</order_cash_amount>' \
                                                               '<order_ship_date>' + order_ship_date + '</order_ship_date>' \
                                                                                                       '<order_ship_days>0</order_ship_days>' \
                                                                                                       '<order_description>' + order_description + '</order_description>' \
                                                                                                                                                   '<notify_url>' + notify_url + '</notify_url>' \
                                                                                                                                                                                 '<validity_time>' + validity_time + '</validity_time>' \
                    + customer_info + \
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


def generate_payoo_params(amount_order, order_description, membership, name, phone, email, user_id, discount_code,
                          price_reducing_code='', data_type='LEAD',
                          domain='https://elsaspeak.com'):
    order_for_payoo = generate_payoo_order(amount_order, order_description, membership,
                                           name, phone, email, user_id, discount_code,
                                           price_reducing_code=price_reducing_code, data_type=data_type, domain=domain)

    payoo_key = settings.PAYOO_KEY.encode()
    payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
    return {
        'payoo_checksum': payoo_checksum,
        'order_for_payoo': order_for_payoo,
    }
