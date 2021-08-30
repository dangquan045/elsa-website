import base64
import datetime
import hashlib
import hmac
import logging
import urllib

import xmltodict
from django.conf import settings
from django.core.management.base import BaseCommand
from django.http import HttpRequest

from elsawebsite.payment_views import PayooNotify
from elsawebsite.utils import payment_portal, zoho, voucher_util, get_device, get_ip

"""
 
"""
logger = logging.getLogger(__name__)


class Command(BaseCommand, PayooNotify):
    help = 'Test rerun momo order api'

    def add_arguments(self, parser):
        parser.add_argument('--voucher', type=str, default='LOUIS_1')
        parser.add_argument('--currency', type=str, default='VND')

    def test_db(self):
        crm_id = str(uuid.uuid4())
        PayPalTweak().create_order_no(crm_id, 'test session')
        x, y = PayPalTweak().get_user_info(f'PAYPAL_{crm_id}')
        self.stdout.write(f"Result {x} {y}", ending='\n')
        assert y == 'test session'

    def test_encode_momo(self):
        requestId = 'b25lX3llYXJfY3JlZGl0X18wODE0NTM4Nzk4X19odW5nLnZ1QGVsc2Fub3cuaW9fX1JFRlZJX19fX0xFQURfX0h1bmcgVEVTVF9fUkVGRVJSQUxfMTIz'
        _ = MomoTweak.break_info(requestId)
        print(_)
        try:
            membership, phone, customer_email, discount_code, price_reducing_code, data_type, name = _[:7]
            lead_source = _[7]
        except (ValueError, IndexError):
            print('fail')

    def process(self, request, data_post):
        device = get_device(request)

        partnerCode = data_post.get('partnerCode')
        accessKey = data_post.get('accessKey')
        requestId = data_post.get('requestId')
        amount = data_post.get('amount')
        order_id = data_post.get('orderId')
        orderInfo = data_post.get('orderInfo')
        orderType = data_post.get('orderType')
        transId = data_post.get('transId')
        message = data_post.get('message')
        localMessage = data_post.get('localMessage')
        responseTime = data_post.get('responseTime')
        errorCode = data_post.get('errorCode')
        payType = data_post.get('payType')
        extraData = data_post.get('extraData').strip()
        signature = data_post.get('signature')

        serectkey = settings.MOMO_SECRET_KEY
        rawSignature = "partnerCode=" + partnerCode + "&accessKey=" + accessKey + "&requestId=" + requestId \
                       + "&amount=" + amount + "&orderId=" + order_id + "&orderInfo=" + orderInfo \
                       + "&orderType=" + orderType + "&transId=" + transId + "&message=" + message \
                       + "&localMessage=" + localMessage + "&responseTime=" + responseTime \
                       + "&errorCode=" + errorCode + "&payType=" + payType + "&extraData=" + extraData

        logger.info('MomoReturn rawSignature {}'.format(rawSignature))
        h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
        check_signature = h.hexdigest()

        if signature != check_signature:
            logger.warning(
                f'MomoReturn Post :: signature {signature} != check_signature {check_signature}')
            return "Your payment did not go through. Please try again"

        if errorCode == '0':
            vnd_amount = amount
            amount = self.convert_to_usd(amount, 'vnd')
            name = extraData
            _ = payment_portal.MomoTweak.break_info(requestId)
            try:
                membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
                lead_source = _[7]
            except ValueError:
                logger.warning(f'Old payoo payment {_}')
                return "Your payment did not go through. Please try again"
            if not discount_code:
                discount_code = 'TELVI'
            quantity = 1
            discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))

            crm_id = payment_portal.MomoTweak.get_user_info(order_id)
            logger.info(f'Payment success order_id: {order_id}')
            try:
                voucher_dict = self.get_voucher_dict(order_id)
                print(f'[voucher_dict] {voucher_dict}')
                voucher_list = self.get_voucher_list(order_id)
                print(f'[voucher_list] {voucher_list}')
            except Exception as e:
                print(str(e))
                return "get_voucher Exception"

            logger.info('Payment %s by Momo success' % _type)
            now = datetime.datetime.now()
            formatted_date = now.strftime("%Y-%m-%d")
            month = now.strftime("%m")
            _membership_amount = amount

            # self.post_to_dynamodb(order_id, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))

            package_dict = self.get_package_dict(membership, discount_code, 'vnd', price_reducing_code, voucher_dict)

            # self.post_to_rev_tracking(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
            #                           str(membership), _membership_amount, device, phone, 'MOMO',
            #                           formatted_date=formatted_date, month=month,
            #                           price_reducing_code=price_reducing_code, package_dict=package_dict)
            # self.post_to_gsheet(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
            #                     str(membership), _membership_amount, device, phone, 'MOMO',
            #                     formatted_date=formatted_date, month=month,
            #                     price_reducing_code=price_reducing_code, package_dict=package_dict)
            # self.save_payment(crm_id, lead_source, 'momo',
            #                   user_info={'name': name, 'email': customer_email, 'phone': phone,
            #                              'type': _type, 'country': 'VN'},
            #                   payment_info={'data': data_post},
            #                   discount_info={'voucher': voucher_list, 'membership': membership,
            #                                  'amount': amount, 'currency': 'USD',
            #                                  'discount_code': discount_code,
            #                                  'price_reducing_code': price_reducing_code,
            #                                  'vnd': vnd_amount},
            #                   campaign_info={})
            # if _type == 'DEAL':
            #     zoho.update_payment_deal_on_zoho(crm_id, voucher_list, 'MOMO')
            # else:
            #     zoho.convert_lead_to_deal(crm_id, 'MoMo', vnd_amount, name, voucher_list)

            name = 'quý khách hàng'
            customer_email = 'EMAIL'
            return str({"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                        'discount_code': discount_code, "is_auto_redeem": False})

        else:
            logger.info(f'Payment by Momo unsuccessful with errorCode {errorCode}')
            return "Your payment did not go through. Please try again"

    def re_run(self, request):
        logger.info(f'MomoReturn Post :: {dict(request.POST.dict())}')
        try:
            return self.process(request, request.POST.dict())
        except Exception as e:
            print(str(e))

    def handle(self, *args, **options):
        request = HttpRequest()
        request.POST._mutable = True
        request.POST.update({
            'partnerCode': 'MOMOHTVH20190312',
            'accessKey': 'FJt0NkSoJ7MMCibQ',
            'requestId': 'MSB4IG94Zm9yZF9hbGxfYm9va3NfXzA5MTU1OTU4NjhfX2FudGhhbmhoYWlAZ21haWwuY29tX19WTk94Zm9yZF9fQ09WSUQ1MF9fTEVBRF9fQW4gVGhhbmggSOG6o2kgX19RVUFOVElUWQ==',
            'amount': '399000',
            'orderId': '3360854000145140720_momo_6d6b36c9',
            'orderInfo': '1 x Oxford All books',
            'orderType': 'momo_wallet',
            'transId': '15757422967',
            'errorCode': '0',
            'message': 'Success',
            'localMessage': 'Thành công',
            'responseTime': '2021-08-21 07:22:30',
            'signature': '38455c90be3a46269945e00d99017fab4d2799fcf99ce735f816b932b6037b2c',
            'extraData': 'An Thanh Hải',
            'payType': 'qr',
        })
        request.POST._mutable = False
        print(self.re_run(request))
