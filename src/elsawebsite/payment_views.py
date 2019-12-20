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
from django.contrib.gis.geoip2 import GeoIP2
from django.shortcuts import render

from .baseviews import BasePaymentView, BasePaymentViewVN
from .utils import get_ip, get_device
from .utils import gsheet
from .utils import fpt
from .utils import zoho
from helper import profile as pf
from .exception import UnimplementedPrice

reader = GeoIP2(settings.GEOIP_PATH)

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
class BogoSpecial(BasePaymentView):

    def get_discount_percent(self, membership, amt):
        if membership == 'lifetime_membership':
            return math.floor((1 - (amt / 400)) * 100)
        elif membership == 'three_months_credit':
            return math.floor((1 - (amt / 9)) * 100)
        elif membership == 'six_months_credit':
            return math.floor((1 - (amt / 18)) * 100)
        elif membership == 'one_year_credit':
            return math.floor((1 - (amt / 30)) * 100)
        elif membership == 'one_month_credit':
            return math.floor((1 - (amt / 4)) * 100)

    def get(self, request):
        country = get_ip(request)
        if country == 'VN':
            page_template = 'pages/paypal-vn.html'
        else:
            page_template = 'pages/paypal.html'
        logger.debug("country code / page template used: ", country, page_template)

        sandbox_url = "https://www.sandbox.paypal.com/cgi-bin/webscr"
        url = "https://www.paypal.com/cgi-bin/webscr"
        tx = request.GET.get('tx')
        amt = request.GET.get('amt')
        discount_code = request.GET.get('item_number')
        sandbox_identity_token = "4VqUtHzj2Y4EsXXnfy1y2QNfq0zmIjgEU8_kSzHAL24y94CJruPYKSiwJ8q"
        identity_token = "nTrjlVA_ckSKqLWSpmbovM41zikLUhjzglf4m1naet9GAwauc8HNsTKCEeC"
        cmd = "_notify-synch"
        body = {"cmd": cmd, "tx": tx, "at": identity_token}
        try:
            voucher_created = self.check_voucher_created(tx)
        except:
            voucher_created = False
            logger.debug("Voucher Created?", voucher_created)
            logger.debug("Current Transaction ID", tx)

        # post transaction ID to paypal url to get transaction details
        paypal_response = requests.post(url, body)

        # split response line by line
        fields = paypal_response.text.split('\n')

        logger.debug("paypal_response status code", paypal_response.status_code)
        transaction_status = fields[0]
        logger.debug("Get Transaction Status", transaction_status)

        if transaction_status == 'SUCCESS':
            # convert response string to dict to extract fields
            transaction_fields = dict()
            for field in fields[1:(len(fields) - 1)]:
                details = field.split('=')
                logger.debug("details", details)
                transaction_fields[details[0]] = details[1]
            logger.debug("transaction_fields", transaction_fields)
            # logger.debug("transaction_fields", transaction_fields)

            # extract transaction fields
            # extract transaction fields
            amt = float(transaction_fields['mc_gross'])
            if amt == 79.99 or amt == 64:
                membership = 'lifetime_membership'
            elif (
                    amt == 23.99 or amt == 26.99 or amt == 29.99 or amt == 43.00 or amt == 52.99 or amt == 55.99 or amt == 59.99):
                membership = 'one_year_credit'
            elif amt == 17.52:
                membership = 'six_months_credit'
            elif amt == 8.99:
                membership = 'three_months_credit'
            else:
                membership = transaction_fields['option_selection1']
            # membership = transaction_fields['option_selection1'] #only works with buy now button, not with shopping cart
            first_name = transaction_fields['first_name']
            last_name = transaction_fields['last_name']
            name = (first_name + ' ' + last_name).replace('+', ' ')
            customer_email = transaction_fields['payer_email'].replace('%40', '@')
            amt = float(transaction_fields['mc_gross'])
            quantity = transaction_fields['quantity']
            discount_percent = self.get_discount_percent(str(membership), float(amt))
            prefix = str(discount_code)
            voucher_json_1 = self.get_voucher_json(
                membership, quantity, discount_percent, prefix, amt)
            if str(membership) == 'lifetime_membership' or str(membership) == 'one_year_credit':
                logger.debug("membership lifetime or one year", membership)
                if str(membership) == 'lifetime_membership':
                    prefix = str(discount_code) + "3MONTH"
                    voucher_json_2 = self.get_voucher_json("three_months_credit", 1, .01, prefix, 0)
                elif str(membership) == 'one_year_credit':
                    prefix = str(discount_code) + "1MONTH"
                    voucher_json_2 = self.get_voucher_json("one_month_credit", 1, .01, prefix, 0)
                if not voucher_created:
                    session_token = self.get_session_token()
                    voucher_list_1 = self.get_voucher(session_token, voucher_json_1)
                    voucher_list_2 = self.get_voucher(session_token, voucher_json_2)
                    voucher_list = voucher_list_1 + voucher_list_2
                    self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                        str(membership))
                    self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership))
                    send_email(name, customer_email, voucher_list, discount_code, country)
                    return render(request, page_template,
                                  {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                                   'discount_code': discount_code})
                else:
                    voucher_list = self.get_voucher_list(tx)
                    return render(request, page_template,
                                  {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                                   'discount_code': discount_code})
            else:
                logger.debug("membership 6month or 3 month", membership)
                if not voucher_created:
                    session_token = self.get_session_token()
                    voucher_list = self.get_voucher(session_token, voucher_json_1)
                    self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                        str(membership))
                    self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership))
                    self.send_email(name, customer_email, voucher_list, discount_code, country)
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
                'ALL_PREFIX': (8.99, 8.09, 12.46, 11.49, 9.99),
            },
            'thb': {
                'ALL_PREFIX': (519, 439, 389,),
                'BDSEACTH': (519, 439),
                'BDUNYTH': (519, 389),
            },
        },
        'one_month_credit': {
            'usd': {
                'ALL_PREFIX': (),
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
                if amount in prices:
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
            if discount_code == 'INFKINYJA':
                voucher_json_2 = self.get_voucher_json(
                    "three_months_credit", 1, 100, "3MFREE", 0
                )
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
class Payoo(BasePaymentViewVN):

    def get(self, request):
        device = get_device(request)
        logger.debug("device: ", device)

        country = get_ip(request)
        if country == 'VN':
            page_template = 'pages/payment/new-vn.html'
        elif country == 'JP':
            page_template = 'pages/payment/new-jp.html'
        else:
            page_template = 'pages/payment/new-en.html'

        tx = request.GET.get('order_no')
        session = request.GET.get('session')
        order_no = request.GET.get('order_no')
        transaction_status = request.GET.get('status')
        checksum = request.GET.get('checksum')
        totalAmount = request.GET.get('totalAmount')

        payoo_key = settings.PAYOO_KEY
        string_check = '%s%s.%s.%s' % (payoo_key, session, order_no, transaction_status)
        payoo_checksum = hashlib.sha512(string_check.encode()).hexdigest()

        if checksum != payoo_checksum:
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

        session = base64.b64decode(session).decode('utf-8')

        try:
            voucher_created = self.check_voucher_created(tx)
        except Exception as e:
            logger.exception(f"Voucher created failed with order Id: {tx}")
            voucher_created = False

        if transaction_status == '1':
            vnd_amount = totalAmount
            totalAmount = self.convert_vnd_to_usd(totalAmount)

            fields = session.split('__')
            quantity = 1
            membership = fields[0]
            phone = fields[1]
            name = fields[2]
            customer_email = fields[2]
            discount_code = fields[3]
            type = fields[4]

            while True:
                try:
                    voucher_created = self.check_voucher_created(tx)
                except Exception as e:
                    voucher_created = False
                if voucher_created:
                    break

            voucher_list = self.get_voucher_list(tx)
            return render(request, page_template,
                          {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                           'discount_code': discount_code})
        else:
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})


@log_api_method
class PayooNotify(BasePaymentViewVN):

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
        logger.info("/notify_payoo: POST {}".format(dict(request.POST)))
        try:
            notify_data = request.POST.get('NotifyData')
            result = xmltodict.parse(notify_data)

            data = result['PayooConnectionPackage']['Data']
            keyFields = result['PayooConnectionPackage']['KeyFields']
            signature = result['PayooConnectionPackage']['Signature']
            payooSessionID = result['PayooConnectionPackage']['PayooSessionID']
            data = base64.b64decode(data).decode('utf-8')
            data = xmltodict.parse(data)

            try:
                PaymentNotification = data['PaymentNotification']['shops']['shop']
                BillingCode = False
            except Exception as e:
                logger.exception("/notify_payoo: Get PaymentNotification from {}".format(data))
                # PaymentNotification = data['PaymentNotification']
                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})

            try:
                tx = PaymentNotification['order_no']
                order_no = PaymentNotification['order_no']
                transaction_status = data['PaymentNotification']['State']
                totalAmount = PaymentNotification['order_cash_amount']
                session = PaymentNotification['session']
                customer_name = PaymentNotification['customer']['name']
                session = base64.b64decode(session).decode('utf-8')
            except Exception as e:
                logger.exception(
                    "/notify_payoo: Get detail from PaymentNotification {}".format(PaymentNotification))
                session = ''
                customer_name = ''
                tx = ''
                order_no = ''
                transaction_status = ''
                totalAmount = ''

            dataHash = self.make_payoo_hash(data['PaymentNotification'], keyFields)

            payoo_checksum = hashlib.sha512(dataHash.encode()).hexdigest()

            if payoo_checksum.upper() != signature:
                logger.debug('Wrong checksum')
                logger.debug('-----begin debug-----')
                logger.debug(dataHash)
                logger.debug(signature)
                logger.debug(payoo_checksum.upper())
                logger.debug('-----end debug-------')
                logger.warning("/notify_payoo: Invalid signature")
                return render(request, 'pages/payoo.html', {'error_message': 'Invalid signature'})
            try:
                voucher_created = self.check_voucher_created(tx)
            except Exception as e:
                logger.exception("/notify_payoo: check_voucher_created {}".format(tx))
                # logger.debug("Voucher created failed: ", e)
                # logger.debug("Current Transaction ID", tx)
                voucher_created = False

            if transaction_status == 'PAYMENT_RECEIVED':
                vnd_amount = totalAmount
                totalAmount = self.convert_vnd_to_usd(totalAmount)
                fields = session.split('__')
                quantity = 1
                membership = fields[0]
                phone = fields[1]
                customer_email = fields[2]
                discount_code = fields[3]
                price_reducing_code = fields[4]
                _type = fields[5]
                customer_country = 'VN'

                quantity = 1
                discount_percent = self.get_discount_percent(str(membership), float(totalAmount))
                discount_code = '%sPA' % discount_code
                voucher_json = self.get_voucher_json(
                    membership, quantity, discount_percent, discount_code, totalAmount)

                if not voucher_created:
                    session_token = self.get_session_token()
                    voucher_list = self.get_voucher(session_token, voucher_json)
                    self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership))
                    self.send_email(customer_name, customer_email, voucher_list,
                                    discount_code, customer_country)
                    now = datetime.datetime.now()
                    formatted_date = now.strftime("%Y-%m-%d")
                    month = now.strftime("%m")
                    self.post_to_rev_tracking(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                              str(membership), totalAmount, device, phone, 'PAYOO',
                                              formatted_date=formatted_date, month=month,
                                              price_reducing_code=price_reducing_code)
                    self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                        str(membership), totalAmount, device, phone, 'PAYOO',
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

    def get(self, request):

        device = get_device(request)
        logger.debug("device: ", device)

        # country = get_ip(request)
        country = 'VN'
        if country == 'VN':
            page_template = 'pages/paypal-vn.html'
        elif country == 'JP':
            page_template = 'pages/paypal-jp.html'
        else:
            page_template = 'pages/paypal.html'

        tx = request.GET.get('order_no')
        session = request.GET.get('session')
        order_no = request.GET.get('order_no')
        transaction_status = request.GET.get('status')
        checksum = request.GET.get('checksum')
        totalAmount = request.GET.get('totalAmount')

        payoo_key = settings.PAYOO_KEY
        string_check = '%s%s.%s.%s' % (payoo_key, session, order_no, transaction_status)
        payoo_checksum = hashlib.sha512(string_check.encode()).hexdigest()

        if checksum != payoo_checksum:
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

        session = base64.b64decode(session).decode('utf-8')

        try:
            voucher_created = self.check_voucher_created(tx)
        except Exception as e:
            logger.exception(f"Voucher created failed with order Id: {tx}")
            voucher_created = False

        if transaction_status == '1':
            vnd_amount = totalAmount
            totalAmount = self.convert_vnd_to_usd(totalAmount)
            fields = session.split('__')
            quantity = 1
            membership = fields[0]
            phone = fields[1]
            name = fields[2]
            customer_email = fields[2]
            discount_code = fields[3]
            price_reducing_code = fields[4]
            _type = fields[5]

            quantity = 1
            discount_percent = self.get_discount_percent(str(membership), float(totalAmount))
            discount_code = '%sPA' % discount_code
            voucher_json = self.get_voucher_json(
                membership, quantity, discount_percent, discount_code, totalAmount)

            if not voucher_created:
                logger.info('Payment %s by Payoo success' % type)
                session_token = self.get_session_token()
                voucher_list = self.get_voucher(session_token, voucher_json)
                self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership))
                self.send_email(customer_email, customer_email,
                                voucher_list, discount_code, country)
                now = datetime.datetime.now()
                formatted_date = now.strftime("%Y-%m-%d")
                month = now.strftime("%m")
                self.post_to_rev_tracking(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership), totalAmount, device, phone, 'PAYOO',
                                          formatted_date=formatted_date, month=month,
                                          price_reducing_code=price_reducing_code)
                self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                    str(membership), totalAmount, device, phone, 'PAYOO',
                                    formatted_date=formatted_date, month=month,
                                    price_reducing_code=price_reducing_code)
                fpt.send_to_fpt(name, customer_email, voucher_list, phone, str(membership), 'PAYOO')
                if _type == 'DEAL':
                    zoho.update_payment_deal_on_zoho(tx, voucher_list, 'PAYOO')
                else:
                    zoho.convert_lead_to_deal(tx, 'Payoo', vnd_amount, name, voucher_list)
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
class MomoReturn(BasePaymentViewVN):

    def post(self, request):
        logger.info(f'MomoReturn Post :: {dict(request.POST)}')
        device = get_device(request)
        logger.debug("device: ", device)

        country = get_ip(request)
        if country == 'VN':
            page_template = 'pages/payment/new-vn.html'
        elif country == 'JP':
            page_template = 'pages/payment/new-jp.html'
        else:
            page_template = 'pages/payment/new-en.html'

        partnerCode = request.POST.get('partnerCode')
        accessKey = request.POST.get('accessKey')
        requestId = request.POST.get('requestId')
        amount = request.POST.get('amount')
        orderId = request.POST.get('orderId')
        orderInfo = request.POST.get('orderInfo')
        orderType = request.POST.get('orderType')
        transId = request.POST.get('transId')
        message = request.POST.get('message')
        localMessage = request.POST.get('localMessage')
        responseTime = request.POST.get('responseTime')
        errorCode = request.POST.get('errorCode')
        payType = request.POST.get('payType')
        extraData = request.POST.get('extraData')
        signature = request.POST.get('signature')

        serectkey = settings.MOMO_SECRET_KEY
        rawSignature = "partnerCode=" + partnerCode + "&accessKey=" + accessKey + "&requestId=" + requestId \
            + "&amount=" + amount + "&orderId=" + orderId + "&orderInfo=" + orderInfo \
            + "&orderType=" + orderType + "&transId=" + transId + "&message=" + message \
            + "&localMessage=" + localMessage + "&responseTime=" + responseTime \
            + "&errorCode=" + errorCode + "&payType=" + payType + "&extraData=" + extraData

        logger.info('MomoReturn rawSignature {}'.format(rawSignature))
        h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
        check_signature = h.hexdigest()

        if signature != check_signature:
            logger.debug(
                f'MomoReturn Post :: signature {signature} != check_signature {check_signature}')
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

        session = base64.b64decode(requestId).decode('utf-8')

        if errorCode == '0':
            vnd_amount = amount
            amount = self.convert_vnd_to_usd(amount)
            fields = session.split('__')
            quantity = 1
            membership = fields[0]
            phone = fields[1]
            name = extraData
            customer_email = fields[2]
            discount_code = fields[3]
            price_reducing_code = fields[4]
            _type = fields[5]

            quantity = 1
            discount_percent = self.get_discount_percent(str(membership), float(amount))
            discount_code = '%sMO' % discount_code

            voucher_json = self.get_voucher_json(
                membership, quantity, discount_percent, discount_code, amount)
            try:
                voucher_created = self.check_voucher_created(orderId)
            except Exception as e:
                logger.exception(f"Voucher created failed with order Id: {orderId}")
                voucher_created = False

            if not voucher_created:
                logger.info('Payment %s by Momo success' % type)
                session_token = self.get_session_token()
                voucher_list = self.get_voucher(session_token, voucher_json)
                self.post_to_dynamodb(orderId, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership))
                self.send_email(name, customer_email, voucher_list, discount_code, country)
                now = datetime.datetime.now()
                formatted_date = now.strftime("%Y-%m-%d")
                month = now.strftime("%m")
                self.post_to_rev_tracking(orderId, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership), amount, device, phone, 'MOMO',
                                          formatted_date=formatted_date, month=month,
                                          price_reducing_code=price_reducing_code)
                self.post_to_gsheet(orderId, discount_percent, voucher_list, customer_email, str(discount_code),
                                    str(membership), amount, device, phone, 'MOMO',
                                    formatted_date=formatted_date, month=month,
                                    price_reducing_code=price_reducing_code)
                fpt.send_to_fpt(name, customer_email, voucher_list, phone, str(membership), 'MOMO')
                if _type == 'DEAL':
                    zoho.update_payment_deal_on_zoho(orderId, voucher_list, 'MOMO')
                else:
                    zoho.convert_lead_to_deal(orderId, 'MoMo', vnd_amount, name, voucher_list)

                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code})
            else:
                voucher_list = self.get_voucher_list(orderId)
                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code})
        else:
            logger.info(f'Payment by Momo unsuccess with errorCode {errorCode}')
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

    def get(self, request):
        device = get_device(request)
        logger.debug("device: ", device)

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
        orderId = request.GET.get('orderId', '')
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
            + "&amount=" + amount + "&orderId=" + orderId + "&orderInfo=" + orderInfo \
            + "&orderType=" + orderType + "&transId=" + transId + "&message=" + message \
            + "&localMessage=" + localMessage + "&responseTime=" + responseTime \
            + "&errorCode=" + errorCode + "&payType=" + payType + "&extraData=" + extraData
        h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
        check_signature = h.hexdigest()
        if signature != check_signature:
            return render(request, 'pages/paypal-vn.html',
                          {"error_message": "Your payment did not go through. Please try again"})

        session = base64.b64decode(requestId).decode('utf-8')

        if errorCode == '0':
            fields = session.split('__')
            name = extraData
            customer_email = fields[2]
            discount_code = fields[3]
            price_reducing_code = fields[4]
            _type = fields[5]

            while True:
                try:
                    voucher_created = self.check_voucher_created(orderId)
                except Exception as e:
                    voucher_created = False
                if voucher_created:
                    break

            voucher_list = self.get_voucher_list(orderId)
            return render(request, page_template,
                          {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                           'discount_code': discount_code})
        else:
            return render(request, 'pages/paypal-vn.html',
                          {"error_message": "Your payment did not go through. Please try again"})


class MomoFix(BasePaymentViewVN):
    def get(self, request):
        data = request.GET
        # data = {
        #     'id': ,
        #     'customer_name': '',
        #     'customer_email': '@gmail.com',
        #     'phone': '',
        #     'membership': 'lifetime_membership'
        # }
        tx = data.get('id')
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        phone = data.get('phone')
        membership = data.get('membership')
        order_description, amount_order = self.get_amount(membership)
        vnd_amount = amount_order
        total_amount = self.convert_to_usd(amount_order, currency='vnd')
        discount_percent = self.get_discount_percent(membership, amount_order)
        price_reducing_code = ''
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
        self.send_email(customer_name, customer_email, voucher_list, discount_code, 'VN')
        fpt.send_to_fpt(customer_name, customer_email, voucher_list, phone, str(membership), 'MOMO')
        zoho.convert_lead_to_deal(tx, 'Momo', vnd_amount, customer_name, voucher_list)
        return render(request, 'pages/paypal-vn.html',
                      {"voucher_list": voucher_list, "customer_email": customer_email, 'name': customer_name,
                       'discount_code': discount_code})


class PayooFix(BasePaymentViewVN):
    def get(self, request):
        _type = 'DEAL'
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
        # }
        tx = data.get('id')
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        phone = data.get('phone')
        membership = data.get('membership')
        order_description, amount_order = self.get_amount(membership)
        vnd_amount = amount_order
        total_amount = self.convert_to_usd(amount_order, currency='vnd')
        discount_percent = self.get_discount_percent(membership, amount_order)
        price_reducing_code = ''
        discount_code = 'TELVIPO'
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
