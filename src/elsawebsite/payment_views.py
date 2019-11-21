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
from django.http import (HttpResponseRedirect)
from django.shortcuts import (render)

from .baseviews import BasePaymentView
from .payment import (send_to_fpt, send_email, post_to_gsheet, convert_lead_to_deal,
                      update_payment_deal_on_zoho)
from .utils import _getIP, get_device

reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')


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
        country = _getIP(request)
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
            voucher_json_1 = self.get_voucher_json(membership, quantity, discount_percent, prefix, amt)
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


class PayPal(BasePaymentView):

    def get_discount_percent(self, membership, amt):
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

    def get(self, request):
        try:
            device = get_device(request)
            logger.debug("device: ", device)
        except Exception as e:
            logger.debug("get device failed")
            device = "Unknown"
        try:
            country = _getIP(request)
            if country == 'VN':
                page_template = 'pages/paypal-vn.html'
            elif country == 'JP':
                page_template = 'pages/paypal-jp.html'
            else:
                page_template = 'pages/paypal.html'
        except Exception as e:
            logger.debug("get IP failed: ", e)
            page_template = 'pages/paypal.html'

        url = "https://www.paypal.com/cgi-bin/webscr"
        # url = "https://www.sandbox.paypal.com/cgi-bin/webscr"
        try:
            tx = request.GET.get('tx')
            amt = request.GET.get('amt')
            discount_code = request.GET.get('item_number')
        except Exception as e:
            logger.debug("get params failed: ", e)

        identity_token = "nTrjlVA_ckSKqLWSpmbovM41zikLUhjzglf4m1naet9GAwauc8HNsTKCEeC"
        # identity_token = "4VqUtHzj2Y4EsXXnfy1y2QNfq0zmIjgEU8_kSzHAL24y94CJruPYKSiwJ8q" #sandbox
        cmd = "_notify-synch"
        body = {"cmd": cmd, "tx": tx, "at": identity_token}
        try:
            voucher_created = self.check_voucher_created(tx)
        except Exception as e:
            logger.debug("Voucher created failed: ", e)
            logger.debug("Current Transaction ID", tx)

        # post transaction ID to paypal url to get transaction details
        try:
            paypal_response = requests.post(url, body)
        except Exception as e:
            logger.debug("Post to paypal failed: ", e)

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
            if (amt == 79.99 or amt == 98.99 or amt == 64 or
                    amt == 90.26 or amt == 122.00 or amt == 72.00 or
                    amt == 75.99 or amt == 85.81 or amt == 99.99 or amt == 2973):
                membership = 'lifetime_membership'
            elif (amt == 23.99 or amt == 26.99 or amt == 29.99 or
                  amt == 43.00 or amt == 52.99 or amt == 34.35 or amt == 35.99 or
                  amt == 59.99 or amt == 38.56 or amt == 55.99 or amt == 53.02 or
                  amt == 1599 or amt == 1399 or amt == 1439):  # 1599 THB
                membership = 'one_year_credit'
            elif (amt == 17.52 or amt == 16.19 or amt == 17.99 or
                  amt == 21.34 or amt == 18.99 or amt == 16.99):
                membership = 'six_months_credit'
            elif (amt == 8.99 or amt == 8.09 or amt == 12.46 or
                  amt == 11.49 or amt == 9.99 or amt == 17.21 or amt == 519 or amt == 439):  # 519 THB
                membership = 'three_months_credit'
            elif amt == 199 or amt == 169:  # 199THB
                membership = 'one_month_credit'
            else:
                membership = transaction_fields['option_selection1']
            last_name = transaction_fields['last_name'].encode('utf-8')
            # logger.debug("last_name: ", last_name)
            # unquoted  = urllib.parse.unquote(last_name)
            try:
                first_name = urllib.parse.unquote(transaction_fields['first_name'])
                last_name = urllib.parse.unquote(transaction_fields['last_name'])
                name = (first_name + ' ' + last_name).replace('+', ' ')
                customer_email = transaction_fields['payer_email'].replace('%40', '@')
                customer_country = transaction_fields['residence_country']
            except Exception as e:
                logger.debug("parsing names failed: ", e)
                first_name = transaction_fields['first_name']
                last_name = transaction_fields['last_name']
                customer_email = transaction_fields['payer_email'].replace('%40', '@')
                customer_country = transaction_fields['residence_country']
            if customer_country == 'VN':
                page_template = 'pages/paypal-vn.html'
            elif customer_country == 'JP':
                page_template = 'pages/paypal-jp.html'
            else:
                page_template = 'pages/paypal.html'
            logger.debug("residence_country: ", customer_country, page_template)

            quantity = transaction_fields['quantity']
            discount_percent = self.get_discount_percent(str(membership), float(amt))

            voucher_json = self.get_voucher_json(membership, quantity, discount_percent, discount_code, amt)
            if not voucher_created:
                session_token = self.get_session_token()
                voucher_list = self.get_voucher(session_token, voucher_json)
                formatted_date = datetime.datetime.now().strftime("%Y-%m-%d")
                self.post_to_rev_tracking(str(membership), voucher_list, customer_email, formatted_date,
                                          str(discount_code), amt, discount_percent, device)
                self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                    str(membership), amt, formatted_date=formatted_date)
                self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership))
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


class Payoo(BasePaymentView):

    def get(self, request):
        try:
            device = get_device(request)
            logger.debug("device: ", device)
        except Exception as e:
            logger.debug("get device failed")
            device = "Unknown"
        try:
            country = _getIP(request)
            if country == 'VN':
                page_template = 'pages/payment/new-vn.html'
            elif country == 'JP':
                page_template = 'pages/payment/new-jp.html'
            else:
                page_template = 'pages/payment/new-en.html'
        except Exception as e:
            logger.debug("get IP failed: ", e)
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
            logger.debug("Voucher created failed: ", e)
            logger.debug("Current Transaction ID", tx)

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
            customer_country = 'VN'

            if customer_country == 'VN':
                page_template = 'pages/payment/new-vn.html'
            elif customer_country == 'JP':
                page_template = 'pages/payment/new-jp.html'
            else:
                page_template = 'pages/payment/new-en.html'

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


class PayooNotify(BasePaymentView):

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
                logger.exception("/notify_payoo: Get detail from PaymentNotification {}".format(PaymentNotification))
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
                type = fields[4]
                customer_country = 'VN'

                quantity = 1
                discount_percent = self.get_discount_percent(str(membership), float(totalAmount))
                discount_code = '%sPA' % discount_code
                voucher_json = self.get_voucher_json(membership, quantity, discount_percent, discount_code, totalAmount)
                if not voucher_created:
                    session_token = self.get_session_token()
                    voucher_list = self.get_voucher(session_token, voucher_json)
                    self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership))
                    send_email(customer_name, customer_email, voucher_list, discount_code, customer_country)
                    post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                   str(membership), totalAmount, 'IPN', phone, 'PAYOO')
                    send_to_fpt(customer_name, customer_email, voucher_list, phone, str(membership), 'PAYOO')
                    if type == 'DEAL':
                        update_payment_deal_on_zoho(tx, voucher_list, 'PAYOO')
                    else:
                        convert_lead_to_deal(tx, 'Payoo', vnd_amount, customer_name, voucher_list)

                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
            else:
                logger.warning("/notify_payoo: Invalid signature")
                return render(request, 'pages/payoo.html', {'error_message': 'Invalid signature'})
        except:
            logger.exception("/notify_payoo: POST {}".format(dict(request.POST)))

    def get(self, request):
        try:
            device = get_device(request)
            logger.debug("device: ", device)
        except Exception as e:
            logger.debug("get device failed")
            device = "Unknown"
        try:
            country = _getIP(request)
            if country == 'VN':
                page_template = 'pages/paypal-vn.html'
            elif country == 'JP':
                page_template = 'pages/paypal-jp.html'
            else:
                page_template = 'pages/paypal.html'
        except Exception as e:
            logger.debug("get IP failed: ", e)
            logger.debug("get IP failed: ", e)
            page_template = 'pages/paypal.html'

        try:
            tx = request.GET.get('order_no')
            session = request.GET.get('session')
            order_no = request.GET.get('order_no')
            transaction_status = request.GET.get('status')
            checksum = request.GET.get('checksum')
            totalAmount = request.GET.get('totalAmount')
        except Exception as e:
            logger.debug("get params failed: ", e)
            logger.debug("get params failed: ", e)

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
            logger.debug("Voucher created failed: ", e)
            logger.debug("Current Transaction ID", tx)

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
            customer_country = 'VN'

            if customer_country == 'VN':
                page_template = 'pages/paypal-vn.html'
            elif customer_country == 'JP':
                page_template = 'pages/paypal-jp.html'
            else:
                page_template = 'pages/paypal.html'
            logger.debug("residence_country: ", customer_country, page_template)

            quantity = 1
            discount_percent = self.get_discount_percent(str(membership), float(totalAmount))
            discount_code = '%sPA' % discount_code
            voucher_json = self.get_voucher_json(membership, quantity, discount_percent, discount_code, totalAmount)

            if not voucher_created:
                logger.info('Payment %s by Payoo success' % type)
                session_token = self.get_session_token()
                voucher_list = self.get_voucher(session_token, voucher_json)
                self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership))
                self.send_email(customer_email, customer_email, voucher_list, discount_code, customer_country)
                post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code),
                               str(membership), totalAmount, device, phone, 'PAYOO')
                send_to_fpt(name, customer_email, voucher_list, phone, str(membership), 'PAYOO')
                if type == 'DEAL':
                    update_payment_deal_on_zoho(tx, voucher_list, 'PAYOO')
                else:
                    convert_lead_to_deal(tx, 'Payoo', vnd_amount, name, voucher_list)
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


class MomoReturn(BasePaymentView):

    def post(self, request):
        try:
            device = get_device(request)
            logger.debug("device: ", device)
        except Exception as e:
            logger.debug("get device failed")
            device = "Unknown"
        try:
            country = _getIP(request)
            if country == 'VN':
                page_template = 'pages/payment/new-vn.html'
            elif country == 'JP':
                page_template = 'pages/payment/new-jp.html'
            else:
                page_template = 'pages/payment/new-en.html'
        except Exception as e:
            logger.debug("get IP failed: ", e)
            logger.debug("get IP failed: ", e)
            page_template = 'pages/payment/new-vn.html'

        try:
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
        except Exception as e:
            logger.debug("get params failed: ", e)
            logger.debug("get params failed: ", e)

        serectkey = settings.MOMO_SECRET_KEY
        rawSignature = "partnerCode=" + partnerCode + "&accessKey=" + accessKey + "&requestId=" + requestId \
                       + "&amount=" + amount + "&orderId=" + orderId + "&orderInfo=" + orderInfo \
                       + "&orderType=" + orderType + "&transId=" + transId + "&message=" + message \
                       + "&localMessage=" + localMessage + "&responseTime=" + responseTime \
                       + "&errorCode=" + errorCode + "&payType=" + payType + "&extraData=" + extraData

        logger.info('Body momo return {}'.format(rawSignature))
        h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
        check_signature = h.hexdigest()

        if signature != check_signature:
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
            type = fields[4]

            if country == 'VN':
                page_template = 'pages/payment/new-vn.html'
            elif country == 'JP':
                page_template = 'pages/payment/new-jp.html'
            else:
                page_template = 'pages/payment/new-en.html'
            logger.debug("residence_country: ", country, page_template)

            quantity = 1
            discount_percent = self.get_discount_percent(str(membership), float(amount))
            discount_code = '%sMO' % discount_code

            voucher_json = self.get_voucher_json(membership, quantity, discount_percent, discount_code, amount)
            try:
                voucher_created = self.check_voucher_created(orderId)
            except Exception as e:
                logger.debug("Voucher created failed: ", e)
                logger.debug("Current Transaction ID", orderId)

            if not voucher_created:
                logger.info('Payment %s by Momo success' % type)
                session_token = self.get_session_token()
                voucher_list = self.get_voucher(session_token, voucher_json)
                self.post_to_dynamodb(orderId, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership))
                send_email(name, customer_email, voucher_list, discount_code, country)
                post_to_gsheet(orderId, discount_percent, voucher_list, customer_email, str(discount_code),
                               str(membership), amount, device, phone, 'MOMO')
                send_to_fpt(name, customer_email, voucher_list, phone, str(membership), 'MOMO')
                if type == 'DEAL':
                    update_payment_deal_on_zoho(orderId, voucher_list, 'MOMO')
                else:
                    convert_lead_to_deal(orderId, 'MoMo', vnd_amount, name, voucher_list)

                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code})
            else:
                voucher_list = self.get_voucher_list(orderId)
                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code})
        else:
            logger.info('Payment by Momo unsuccess')
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

    def get(self, request):
        try:
            device = get_device(request)
            logger.debug("device: ", device)
        except Exception as e:
            logger.debug("get device failed")
            device = "Unknown"
        try:
            country = _getIP(request)
            if country == 'VN':
                page_template = 'pages/payment/new-vn.html'
            elif country == 'JP':
                page_template = 'pages/payment/new-jp.html'
            else:
                page_template = 'pages/payment/new-en.html'
        except Exception as e:
            logger.debug("get IP failed: ", e)
            logger.debug("get IP failed: ", e)
            page_template = 'pages/payment/new-vn.html'

        try:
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
        except Exception as e:
            logger.debug("get params failed: ", e)
            logger.debug("get params failed: ", e)
            return HttpResponseRedirect('/')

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
            type = fields[4]

            if country == 'VN':
                page_template = 'pages/payment/new-vn.html'
            elif country == 'JP':
                page_template = 'pages/payment/new-jp.html'
            else:
                page_template = 'pages/payment/new-en.html'
            logger.debug("residence_country: ", country, page_template)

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
