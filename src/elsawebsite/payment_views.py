import base64
import datetime
import hashlib
import hmac
import logging
import math
import urllib

import requests
import xmltodict
from django.conf import settings
from django.shortcuts import render

from .baseviews import BasePaymentView, BasePaymentViewVN
from .utils import get_ip, get_device
from .utils import fpt
from .utils import zoho
from .utils import payment_portal
from helper import profile as pf
from .exception import UnimplementedPrice

logger = logging.getLogger('logdna')

log_all_view_function = pf.create_exception_log_decorator_for_class(logger=logger,
                                                                    pre_message='Exception on Payment view',
                                                                    pos_message='Please review the code', group='all')

log_api_method = pf.create_exception_log_decorator_for_class(logger=logger,
                                                             pre_message='Exception on Payment view',
                                                             pos_message='Please review the code', group='get post',
                                                             from_email=settings.EMAIL_HOST_USER,
                                                             to_emails=('hung.vu@elsanow.io',)
                                                             )


@log_api_method
class PayPal(BasePaymentView):
    _currencies_ = ['usd', 'thb']
    _all_prefix_ = {
        'usd': (),
        'thb': ('BDSEACTH', 'WEBTHPRO', 'BDUNYTH', 'APPTH01', 'EMATHHO', 'EMATHWE'),
    }

    _price_ = {
        'lifetime_membership': {
            'usd': {
                'ALL_PREFIX': (494.99, 79.99, 98.99, 64, 90.26, 122.00, 72.00, 75.99, 85.81, 99.99, 68.99)
            },
            'thb': {
                'ALL_PREFIX': (14865, 2973,)
            },
        },
        'one_year_credit': {
            'usd': {
                'ALL_PREFIX': (75, 23.99, 26.99, 29.99, 43.00, 52.99, 34.35, 35.99, 59.99, 38.56, 55.99, 53.02, 128.12)
            },
            'thb': {
                'ALL_PREFIX': (1599, 1439, 1399, 1289,),
                'BDSEACTH': (1599, 1399),
                'BDUNYTH': (1599, 1289),
            },
        },
        'six_months_credit': {
            'usd': {
                'ALL_PREFIX': (20, 17.52, 16.19, 17.99, 21.34, 18.99, 16.99),
            },
            'thb': {
                'ALL_PREFIX': ()
            },
        },
        'three_months_credit': {
            'usd': {
                'ALL_PREFIX': (8.99, 8.09, 12.46, 11.49, 9.99, 12.99),
            },
            'thb': {
                'ALL_PREFIX': (519, 439, 389,),
                'BDSEACTH': (519, 439),
                'BDUNYTH': (519, 389),
            },
        },
        'one_month_credit': {
            'usd': {
                'ALL_PREFIX': (5.56,),
            },
            'thb': {
                'ALL_PREFIX': (199, 169, 149),
                'BDSEACTH': (199, 169),
                'BDUNYTH': (199, 149),
            },
        }
    }

    def check_prefix(self, prefix):
        for currency, prefix_list in self._all_prefix_.items():
            if prefix in prefix_list:
                return currency
        return 'usd'

    def get_price_list(self, membership, currency, prefix):
        return self._price_.get(membership, {}).get(currency, {}).get(prefix, ())

    def get_discount_percent(self, membership, amt, currency='usd', prefix='ALL_PREFIX'):
        prices = self.get_price_list(membership, currency, prefix)
        if len(prices) == 0:
            prices = self.get_price_list(membership, currency, 'ALL_PREFIX')
        assert len(prices) > 0
        full_price = max(prices)
        return math.ceil((1 - (float(amt) / full_price)) * 100)

    def old_get_discount_percent(self, membership, amt):
        if membership == 'lifetime_membership':
            if amt == 90.26:
                full_price = 452
            elif amt == 98.99:
                full_price = 494.99
            elif amt == 85.81:
                return 79
            else:
                full_price = 400
            return math.ceil((1 - (amt / full_price)) * 100)
        elif membership == 'three_months_credit':
            if amt == 11.49:
                return 10
            elif amt == 9.99:
                return 20
            else:
                return 0
        elif membership == 'six_months_credit':
            if amt == 18.99:
                return 10
            elif amt == 16.99:
                return 20
            else:
                return 0
        elif membership == 'one_year_credit':
            if amt == 34.35:
                return math.floor((1 - (amt / 43)) * 100)
            elif amt == 43:
                return math.floor((1 - (amt / 54)) * 100)
            elif amt == 52.99:
                return math.floor((1 - (amt / 65)) * 100)
            elif amt == 59.99 or amt == 55.99:
                return math.floor((1 - (amt / 75)) * 100)
            elif amt == 29.99:
                return 28
            elif amt == 38.56:
                return 15
            return math.floor((1 - (amt / 30)) * 100)
        elif membership == 'one_month_credit':
            return math.floor((1 - (amt / 4)) * 100)

    def get_membership_currency(self, amount, prefix):
        for membership, _currencies in self._price_.items():
            for currency, _prefixes in _currencies.items():
                if prefix in _prefixes:
                    prices = _prefixes[prefix]
                else:
                    prices = _prefixes.get('ALL_PREFIX', ())
                    print("PIRCES, ", prices)
                if amount in prices:
                    print("amount: ", amount)
                    return membership, currency
        currency = self.check_prefix(prefix)
        return None, currency

    def get(self, request):
        device = get_device(request)

        country = get_ip(request)
        if country == 'VN':
            page_template = 'pages/paypal-vn.html'
        elif country == 'JP':
            page_template = 'pages/paypal-jp.html'
        else:
            page_template = 'pages/paypal.html'

        url = "https://www.paypal.com/cgi-bin/webscr"
        # url = "https://www.sandbox.paypal.com/cgi-bin/webscr"

        tx = request.GET.get('tx')
        amt = request.GET.get('amt')
        discount_code = request.GET.get('item_number')

        identity_token = "nTrjlVA_ckSKqLWSpmbovM41zikLUhjzglf4m1naet9GAwauc8HNsTKCEeC"
        # identity_token = "4VqUtHzj2Y4EsXXnfy1y2QNfq0zmIjgEU8_kSzHAL24y94CJruPYKSiwJ8q" #sandbox
        cmd = "_notify-synch"
        body = {"cmd": cmd, "tx": tx, "at": identity_token}
        try:
            voucher_created = self.check_voucher_created(tx)
        except Exception as e:
            logger.debug("Voucher created failed: ", e)
            logger.debug("Current Transaction ID", tx)
            voucher_created = False

        # post transaction ID to paypal url to get transaction details
        paypal_response = requests.post(url, body)
        fields = paypal_response.text.split('\n')
        transaction_status = fields[0]

        if transaction_status == 'SUCCESS':
            # convert response string to dict to extract fields
            logger.info('Payment by Paypal success, country %s' % country)
            transaction_fields = dict()
            for field in fields[1:(len(fields) - 1)]:
                details = field.split('=')
                logger.debug("details", details)
                transaction_fields[details[0]] = details[1]

            # extract transaction fields
            amt = float(transaction_fields['mc_gross'])
            membership, currency = self.get_membership_currency(amt, discount_code)
            logger.debug("membership: %s currency %s" % (membership, currency))
            if not membership:
                if 'option_selection1' in transaction_fields:
                    membership = transaction_fields['option_selection1']
                else:
                    # TODO: compare (<>) money to set membership
                    raise UnimplementedPrice(f'price {amt} is not set')

            first_name = transaction_fields['first_name']
            last_name = transaction_fields['last_name']
            customer_email = transaction_fields['payer_email'].replace('%40', '@')
            customer_country = transaction_fields['residence_country']

            try:
                first_name = urllib.parse.unquote(first_name)
                last_name = urllib.parse.unquote(last_name)
            except Exception as e:
                logger.debug("unquote names failed: ", e)

            name = (first_name + ' ' + last_name).replace('+', ' ')

            if customer_country == 'VN':
                page_template = 'pages/payment/new-vn.html'
            elif customer_country == 'JP':
                page_template = 'pages/paypal-jp.html'
            else:
                page_template = 'pages/payment/new-en.html'

            quantity = transaction_fields['quantity']
            usd_amount = self.convert_to_usd(amt, currency)
            # discount_percent = self.get_discount_percent(membership, amt, currency, discount_code)
            discount_percent = self.old_get_discount_percent(membership, amt)
            # group discount
            if discount_code == 'APPVI03' and amt == 128.12:
                quantity = 5
                membership = "one_year_credit"
            voucher_json = self.get_voucher_json(
                membership, quantity, discount_percent, discount_code, usd_amount)
            # if discount_code == 'INFKINYJA':
            # 	voucher_json_2 = self.get_voucher_json(
            # 		"three_months_credit", 1, 100, "3MFREE", 0
            # 	)
            # else:
            voucher_json_2 = None
            if not voucher_created:
                session_token = self.get_session_token()
                voucher_list = self.get_voucher(session_token, voucher_json)
                if voucher_json_2:
                    voucher_list += self.get_voucher(session_token, voucher_json_2)
                formatted_date = datetime.datetime.now().strftime("%Y-%m-%d")
                self.post_to_rev_tracking(tx, discount_percent, voucher_list, customer_email, discount_code,
                                          membership, amt, formatted_date=formatted_date, device=device)
                self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, discount_code,
                                    membership, amt, formatted_date=formatted_date, device=device)
                self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, discount_code,
                                      membership)
                self.send_email(name, customer_email, voucher_list, discount_code, customer_country)
                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code})
            else:
                voucher_list = self.get_voucher_list(tx)
                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code})
        else:
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})


@log_api_method
class PayooNotify(BasePaymentViewVN):
    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: from payoo portal
        :return:
        """
        country = get_ip(request)
        if country == 'VN':
            page_template = 'pages/payment/new-vn.html'
        elif country == 'JP':
            page_template = 'pages/payment/new-jp.html'
        else:
            page_template = 'pages/payment/new-en.html'

        order_no = request.GET.get('order_no')
        tx, session = payment_portal.PayooTweak.get_user_info(order_no)
        session = request.GET.get('session', session)
        transaction_status = request.GET.get('status')
        checksum = request.GET.get('checksum')
        total_amount = request.GET.get('totalAmount')

        payoo_key = settings.PAYOO_KEY
        string_check = '%s%s.%s.%s' % (payoo_key, session, order_no, transaction_status)
        payoo_checksum = hashlib.sha512(string_check.encode()).hexdigest()

        if checksum != payoo_checksum:
            logger.warning(
                'Thankyou payoo wrong checksum {checksum} compare with {payoo_checksum} generated from {string_check}')
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

        if transaction_status == '1':
            membership, phone, customer_email, discount_code, price_reducing_code, data_type, name = payment_portal.PayooTweak.break_info(
                session)
            try:
                self.wait_for_voucher(tx)
            except:
                logger.exception('wait_for_voucher on payoo thankyou api')
                return render(request, page_template,
                              {"error_message": "Sorry, sytem timeout. Please contact us if you need support!"})
            voucher_list = self.get_voucher_list(tx)
            return render(request, page_template,
                          {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                           'discount_code': discount_code})
        else:
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

    def make_payoo_hash(self, data, keyFields):
        keyFields = keyFields.split('|')
        try:
            orderDetail = data['shops']['shop']
        except:
            orderDetail = data

        try:
            BillingCode = data['BillingCode']
        except:
            BillingCode = ''

        if BillingCode:
            try:
                strData = '%s' % settings.PAYOO_KEY
                for v in keyFields:
                    if v == 'ShopID':
                        v = 'ShopId'
                    strData += '|%s' % orderDetail[v]
            except Exception as e:
                strData = ''
            return strData
        else:
            try:
                orderDetail = data['shops']['shop']
                strData = '%s|%s|%s|%s' % (
                    settings.PAYOO_KEY, data['PaymentMethod'], data['State'], orderDetail['session'])
                del orderDetail['session']
                del orderDetail['customer']
                if 'ShippingDays' not in keyFields:
                    del orderDetail['order_ship_days']
                for k, v in orderDetail.items():
                    if k == 'order_description':
                        v = urllib.parse.unquote(v)
                    strData += '|%s' % v
            except Exception as e:
                strData = ''
            return strData

    def post(self, request):
        device = get_device(request)
        logger.info("/notify_payoo: POST {}".format(dict(request.POST.dict())))
        try:
            notify_data = request.POST.get('NotifyData')
            result = xmltodict.parse(notify_data)

            data = result['PayooConnectionPackage']['Data']
            keyFields = result['PayooConnectionPackage']['KeyFields']
            signature = result['PayooConnectionPackage']['Signature']
            # payooSessionID = result['PayooConnectionPackage']['PayooSessionID']
            data = base64.b64decode(data).decode('utf-8')
            data = xmltodict.parse(data)

            try:
                if 'shops' in data['PaymentNotification']:  # pay online
                    PaymentNotification = data['PaymentNotification']['shops']['shop']

                    order_no = PaymentNotification['order_no']
                    tx, session = payment_portal.PayooTweak.get_user_info(order_no)
                    transaction_status = data['PaymentNotification']['State']
                    total_amount = PaymentNotification['order_cash_amount']
                    session = PaymentNotification.get('session', session)
                    customer_name = PaymentNotification['customer']['name']
                else:  # pay at store
                    PaymentNotification = data['PaymentNotification']

                    order_no = PaymentNotification['OrderNo']
                    tx, session = payment_portal.PayooTweak.get_user_info(order_no)
                    transaction_status = data['PaymentNotification']['State']
                    total_amount = PaymentNotification['OrderCashAmount']
                    customer_name = ''
            except Exception as e:
                logger.exception("/notify_payoo: Get PaymentNotification from {}".format(data))
                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})

            dataHash = self.make_payoo_hash(data['PaymentNotification'], keyFields)

            payoo_checksum = hashlib.sha512(dataHash.encode()).hexdigest()

            if payoo_checksum.upper() != signature:
                logger.warning(
                    "/notify_payoo: Invalid signature {payoo_checksum.upper()}, correct is {signature}")
                return render(request, 'pages/payoo.html', {'error_message': 'Invalid signature'})
            try:
                voucher_created = self.check_voucher_created(tx)
            except Exception as e:
                logger.exception("/notify_payoo: check_voucher_created {}".format(tx))
                voucher_created = False

            if transaction_status == 'PAYMENT_RECEIVED':
                vnd_amount = total_amount
                total_amount = self.convert_vnd_to_usd(total_amount)
                membership, phone, customer_email, discount_code, price_reducing_code, _type, name = payment_portal.PayooTweak.break_info(
                    session)
                if not customer_name:
                    customer_name = name
                customer_country = 'VN'

                quantity = 1
                discount_percent = self.get_discount_percent(str(membership), float(total_amount))
                discount_code = '%sPA' % discount_code
                # TODO: handle bunch of products
                voucher_json = self.get_voucher_json(
                    membership, quantity, discount_percent, discount_code, total_amount)

                if not voucher_created:
                    self.code_applied(price_reducing_code)
                    session_token = self.get_session_token()
                    voucher_list = self.get_voucher(session_token, voucher_json)
                    self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership))
                    self.send_email(customer_name, customer_email, voucher_list,
                                    discount_code, customer_country, **self.bonus(price_reducing_code, membership=membership))
                    now = datetime.datetime.now()
                    formatted_date = now.strftime("%Y-%m-%d")
                    month = now.strftime("%m")
                    self.post_to_rev_tracking(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                              str(membership), total_amount, device, phone, 'PAYOO',
                                              formatted_date=formatted_date, month=month,
                                              price_reducing_code=price_reducing_code)
                    self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                        str(membership), total_amount, device, phone, 'PAYOO',
                                        formatted_date=formatted_date, month=month,
                                        price_reducing_code=price_reducing_code)
                    fpt.send_to_fpt(customer_name, customer_email, voucher_list,
                                    phone, str(membership), 'PAYOO')
                    if _type == 'DEAL':
                        zoho.update_payment_deal_on_zoho(tx, voucher_list, 'PAYOO')
                    else:
                        zoho.convert_lead_to_deal(tx, 'Payoo', vnd_amount,
                                                  customer_name, voucher_list)

                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
            else:
                logger.warning("/notify_payoo: Invalid signature")
                return render(request, 'pages/payoo.html', {'error_message': 'Invalid signature'})
        except:
            logger.exception("/notify_payoo: POST {}".format(dict(request.POST)))


@log_api_method
class MomoReturn(BasePaymentViewVN):
    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: from momo portal
        :return:
        """
        country = get_ip(request)
        if country == 'VN':
            page_template = 'pages/payment/new-vn.html'
        elif country == 'JP':
            page_template = 'pages/payment/new-jp.html'
        else:
            page_template = 'pages/payment/new-en.html'
        partnerCode = request.GET.get('partnerCode', '')
        accessKey = request.GET.get('accessKey', '')
        requestId = request.GET.get('requestId', '')
        amount = request.GET.get('amount', '')
        order_id = request.GET.get('orderId', '')
        orderInfo = request.GET.get('orderInfo', '')
        orderType = request.GET.get('orderType', '')
        transId = request.GET.get('transId', '')
        message = request.GET.get('message', '')
        localMessage = request.GET.get('localMessage', '')
        responseTime = request.GET.get('responseTime', '')
        errorCode = request.GET.get('errorCode', '')
        payType = request.GET.get('payType', '')
        extraData = request.GET.get('extraData', '')
        signature = request.GET.get('signature', '')

        serectkey = settings.MOMO_SECRET_KEY
        rawSignature = "partnerCode=" + partnerCode + "&accessKey=" + accessKey + "&requestId=" + requestId \
            + "&amount=" + amount + "&orderId=" + order_id + "&orderInfo=" + orderInfo \
            + "&orderType=" + orderType + "&transId=" + transId + "&message=" + message \
            + "&localMessage=" + localMessage + "&responseTime=" + responseTime \
            + "&errorCode=" + errorCode + "&payType=" + payType + "&extraData=" + extraData
        h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
        check_signature = h.hexdigest()
        if signature != check_signature:
            return render(request, 'pages/paypal-vn.html',
                          {"error_message": "Your payment did not go through. Please try again"})

        if errorCode == '0':
            _, _, customer_email, discount_code, _, _ = payment_portal.MomoTweak.break_info(
                requestId)
            name = extraData
            crm_id = payment_portal.MomoTweak.get_user_info(order_id)
            try:
                self.wait_for_voucher(crm_id)
            except:
                logger.exception('wait_for_voucher on momo thankyou api')
                return render(request, page_template,
                              {"error_message": "Sorry, sytem timeout. Please contact us if you need support!"})

            voucher_list = self.get_voucher_list(crm_id)
            return render(request, page_template,
                          {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                           'discount_code': discount_code})
        else:
            return render(request, 'pages/paypal-vn.html',
                          {"error_message": "Your payment did not go through. Please try again"})

    def process(self, request, data_post):
        device = get_device(request)
        logger.debug("device: ", device)

        country = get_ip(request)
        if country == 'VN':
            page_template = 'pages/payment/new-vn.html'
        elif country == 'JP':
            page_template = 'pages/payment/new-jp.html'
        else:
            page_template = 'pages/payment/new-en.html'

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
        extraData = data_post.get('extraData')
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
                f'MomoReturn Post :: signature {signature} != check_signature {check_signature} -> Try to remove space.')
            # Try remove space:
            rawSignature = rawSignature.strip()
            h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
            check_signature = h.hexdigest()
            if signature != check_signature:
                logger.warning(
                    f'MomoReturn Post :: signature {signature} != check_signature {check_signature}')
                return render(request, page_template,
                              {"error_message": "Your payment did not go through. Please try again"})

        if errorCode == '0':
            vnd_amount = amount
            amount = self.convert_vnd_to_usd(amount)
            name = extraData
            membership, phone, customer_email, discount_code, price_reducing_code, _type = payment_portal.MomoTweak.break_info(
                requestId)

            quantity = 1
            discount_percent = self.get_discount_percent(str(membership), float(amount))
            discount_code = '%sMO' % discount_code
            # TODO: handle bunch of products
            voucher_json = self.get_voucher_json(
                membership, quantity, discount_percent, discount_code, amount)
            crm_id = payment_portal.MomoTweak.get_user_info(order_id)
            try:
                voucher_created = self.check_voucher_created(crm_id)
            except Exception as e:
                logger.exception(f"Voucher created failed with order Id: {crm_id}")
                voucher_created = False

            if not voucher_created:
                logger.info('Payment %s by Momo success' % _type)
                self.code_applied(price_reducing_code)
                session_token = self.get_session_token()
                voucher_list = self.get_voucher(session_token, voucher_json)
                self.post_to_dynamodb(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership))

                self.send_email(name, customer_email, voucher_list, discount_code, country,
                                **self.bonus(price_reducing_code, membership=membership))
                now = datetime.datetime.now()
                formatted_date = now.strftime("%Y-%m-%d")
                month = now.strftime("%m")
                self.post_to_rev_tracking(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership), amount, device, phone, 'MOMO',
                                          formatted_date=formatted_date, month=month,
                                          price_reducing_code=price_reducing_code)
                self.post_to_gsheet(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                                    str(membership), amount, device, phone, 'MOMO',
                                    formatted_date=formatted_date, month=month,
                                    price_reducing_code=price_reducing_code)
                fpt.send_to_fpt(name, customer_email, voucher_list, phone, str(membership), 'MOMO')
                if _type == 'DEAL':
                    zoho.update_payment_deal_on_zoho(crm_id, voucher_list, 'MOMO')
                else:
                    zoho.convert_lead_to_deal(crm_id, 'MoMo', vnd_amount, name, voucher_list)

                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code})
            else:
                voucher_list = self.get_voucher_list(crm_id)
                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code})
        else:
            logger.info(f'Payment by Momo unsuccess with errorCode {errorCode}')
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

    def post(self, request):
        logger.info(f'MomoReturn Post :: {dict(request.POST.dict())}')
        return self.process(request, request.POST.dict())


class MomoFix(BasePaymentViewVN):
    def rerun_post(self, request):
        # Put data_post here to rerun
        data_post = {}
        return MomoReturn().process(request, data_post)

    def get(self, request):
        # return self.rerun_post(request, )
        data = request.GET
        _type = 'LEAD'
        rev_sheet_record = False
        count_discount_code_applied = True
        # data = {
        #     'id': ,
        #     'customer_name': '',
        #     'customer_email': '@gmail.com',
        #     'phone': '',
        #     'membership': 'lifetime_membership'
        #     'type': 'LEAD'
        #     'requestId': ''
        # }
        tx = payment_portal.MomoTweak.get_user_info(data.get('id'))
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        phone = data.get('phone')
        membership = data.get('membership')
        _type = data.get('type', _type)
        order_description, amount_order = self.get_amount(membership)
        vnd_amount = amount_order
        total_amount = self.convert_to_usd(amount_order, currency='vnd')
        discount_percent = self.get_discount_percent(membership, amount_order)
        price_reducing_code = ''
        if data.get('requestId'):
            membership, phone, customer_email, discount_code, price_reducing_code, _type = payment_portal.MomoTweak.break_info(
                data.get('requestId'))
        if count_discount_code_applied:
            self.code_applied(price_reducing_code)
        discount_code = 'TELVIMO'
        voucher_json = {
            "name": "automated_voucher",
            "type": "subscription",
            "value": membership,
            "quantity": 1,
            "expire_at": '30180914',
            "number_of_uses": 1,
            "allow_multiple": True,
            "discount": str(discount_percent),
            "prefix": str(discount_code).replace(" ", "_"),
            "price": float(total_amount)
        }

        session_token = self.get_session_token()
        voucher_list = self.get_voucher(session_token, voucher_json)
        print(voucher_list)
        now = datetime.datetime.now()
        formatted_date = now.strftime("%Y-%m-%d")
        month = now.strftime("%m")
        if _type == 'DEAL':
            zoho.update_payment_deal_on_zoho(tx, voucher_list, 'MOMO')
            if rev_sheet_record:
                self.post_to_rev_tracking(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership), total_amount, 'IPN', phone, 'MOMO',
                                          formatted_date=formatted_date, month=month,
                                          price_reducing_code=price_reducing_code)
                self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                    str(membership), total_amount, 'IPN', phone, 'MOMO',
                                    formatted_date=formatted_date, month=month,
                                    price_reducing_code=price_reducing_code)
                self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership))
        else:
            self.post_to_rev_tracking(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership), total_amount, 'IPN', phone, 'MOMO',
                                      formatted_date=formatted_date, month=month,
                                      price_reducing_code=price_reducing_code)
            self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                str(membership), total_amount, 'IPN', phone, 'MOMO',
                                formatted_date=formatted_date, month=month,
                                price_reducing_code=price_reducing_code)
            self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                  str(membership))
            zoho.convert_lead_to_deal(tx, 'Momo', vnd_amount, customer_name, voucher_list)
        self.send_email(customer_name, customer_email, voucher_list, discount_code, 'VN')
        fpt.send_to_fpt(customer_name, customer_email, voucher_list, phone, str(membership), 'MOMO')

        return render(request, 'pages/paypal-vn.html',
                      {"voucher_list": voucher_list, "customer_email": customer_email, 'name': customer_name,
                       'discount_code': discount_code})


class PayooFix(BasePaymentViewVN):
    def get(self, request):
        _type = 'DEAL'
        rev_sheet_record = False
        count_discount_code_applied = True
        country = 'VN'
        if country == 'VN':
            page_template = 'pages/paypal-vn.html'
        elif country == 'JP':
            page_template = 'pages/paypal-jp.html'
        else:
            page_template = 'pages/paypal.html'
        data = request.GET
        # data = {
        #     'id': ,
        #     'customer_name': '',
        #     'customer_email': '@gmail.com',
        #     'phone': '',
        #     'membership': 'lifetime_membership'
        #     'type': 'DEAL'
        # }
        tx, _ = payment_portal.PayooTweak.get_user_info(data.get('id'))
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        phone = data.get('phone')
        membership = data.get('membership')
        _type = data.get('type', _type)
        order_description, amount_order = self.get_amount(membership)
        vnd_amount = amount_order
        total_amount = self.convert_to_usd(amount_order, currency='vnd')
        discount_percent = self.get_discount_percent(membership, amount_order)
        price_reducing_code = ''
        if _:
            membership, phone, customer_email, discount_code, price_reducing_code, data_type, name = payment_portal.PayooTweak.break_info(
                _)
        if count_discount_code_applied:
            self.code_applied(price_reducing_code)
        discount_code = 'TELVIPA'
        voucher_json = {
            "name": "automated_voucher",
            "type": "subscription",
            "value": membership,
            "quantity": 1,
            "expire_at": '30180914',
            "number_of_uses": 1,
            "allow_multiple": True,
            "discount": str(discount_percent),
            "prefix": str(discount_code).replace(" ", "_"),
            "price": float(total_amount)
        }
        session_token = self.get_session_token()
        voucher_list = self.get_voucher(session_token, voucher_json)
        print(voucher_list)
        self.send_email(customer_email, customer_email, voucher_list, discount_code, country)
        fpt.send_to_fpt(customer_name, customer_email, voucher_list,
                        phone, str(membership), 'PAYOO')
        if _type == 'DEAL':
            zoho.update_payment_deal_on_zoho(tx, voucher_list, 'PAYOO')
            if rev_sheet_record:
                self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership))
                now = datetime.datetime.now()
                formatted_date = now.strftime("%Y-%m-%d")
                month = now.strftime("%m")
                self.post_to_rev_tracking(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership), total_amount, 'IPN', phone, 'PAYOO',
                                          formatted_date=formatted_date, month=month,
                                          price_reducing_code=price_reducing_code)
                self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                    str(membership), total_amount, 'IPN', phone, 'PAYOO',
                                    formatted_date=formatted_date, month=month,
                                    price_reducing_code=price_reducing_code)
        else:
            self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                  str(membership))
            now = datetime.datetime.now()
            formatted_date = now.strftime("%Y-%m-%d")
            month = now.strftime("%m")
            self.post_to_rev_tracking(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership), total_amount, 'IPN', phone, 'PAYOO',
                                      formatted_date=formatted_date, month=month,
                                      price_reducing_code=price_reducing_code)
            self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                str(membership), total_amount, 'IPN', phone, 'PAYOO',
                                formatted_date=formatted_date, month=month,
                                price_reducing_code=price_reducing_code)
            zoho.convert_lead_to_deal(tx, 'Payoo', vnd_amount, customer_name, voucher_list)
        return render(request, page_template,
                      {"voucher_list": voucher_list, "customer_email": customer_email, 'name': customer_name,
                       'discount_code': discount_code})
