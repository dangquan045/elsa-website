import base64
import datetime
import hashlib
import hmac
import json
import logging
import math
import urllib
from urllib import parse

import requests
import xmltodict
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render, redirect

from api.models import PaypalPending, PaypalPayment, MojoPayment, XenditPayment, Subscription, SuccessPayment
from elsawebsite.discount_plan import DiscountFirst, PACKAGES
from elsawebsite.utils import email
from elsawebsite.utils.currency_format import two_decimal_number
from elsawebsite.utils.payment_portal import PayPalTweak, MojoTweak, XenditTweak, StripeSubTweak, StripeOnetimeTweak, \
    generate_shopee_signature, ShopeeTweak, generate_redirect_shopee_signature, generate_shopee_signature_check
from helper import profile as pf
from zohoelsa.models import LeadsGlobal
from .baseviews import BasePaymentView, BasePaymentViewVN, BasePaymentViewPP, MultiMembership
from .landing_views import BaseLandingView
from .exception import UnimplementedPrice
from .utils import fpt
from .utils import get_ip, get_device
from .utils import payment_portal
from .utils import zoho

PAYPAL_METHOD = settings.PAYPAL_METHOD
logger = logging.getLogger(__name__)

log_all_view_function = pf.create_exception_log_decorator_for_class(logger=logger,
                                                                    pre_message='Exception on Payment view',
                                                                    pos_message='Please review the code', group='all')

log_api_method_paypal = pf.create_exception_log_decorator_for_class(logger=logger,
                                                                    pre_message='Exception on Payment view',
                                                                    pos_message='Please review the code', group='get post',
                                                                    from_email=settings.EMAIL_HOST_USER,
                                                                    to_emails=settings.ADMIN_MAILS
                                                                    )

log_api_method = pf.create_exception_log_decorator_for_class(logger=logger,
                                                             pre_message='Exception on Payment view',
                                                             pos_message='Please review the code', group='get post',
                                                             from_email=settings.EMAIL_HOST_USER,
                                                             to_emails=settings.ADMIN_MAILS
                                                             )


class NewPayPal(BasePaymentViewPP):

    def check_price(self, discount_code, currency, price, membership):
        discount_first = DiscountFirst(discount_code, currency)
        return discount_first.check_membership(price, membership)

    def get_name(self, customer_country):
        if customer_country == 'VN':
            return 'quý khách hàng'
        elif customer_country == 'JP':
            return ''
        elif customer_country == 'TH':
            return ''
        else:
            return 'Sir/Madam'

    def get_paypal_data(self, tx):
        url = settings.PAYPAL_URL
        identity_token = settings.PAYPAL_IDENTITY_TOKEN

        body = {"cmd": "_notify-synch", "tx": tx, "at": identity_token}
        paypal_response = requests.post(url, body)

        fields = paypal_response.text.split('\n')
        response_status = fields[0]
        transaction_fields = dict()
        for field in fields[1:(len(fields) - 1)]:
            details = field.split('=')
            try:
                transaction_fields[details[0]] = details[1]
            except IndexError:
                raise IndexError(f"details: {details}")

        return response_status, transaction_fields

    @pf.run_async_in_thread
    def saving_pending_payment(self, tx, url, paypal_data):
        customer_email = paypal_data.get('payer_email').replace('%40', '@')
        PaypalPending.get_or_create(tx=tx, url=url, email=customer_email, data=paypal_data)

    def is_match(self, paypal_data, amt, order_no, membership, currency, signature):
        """
        Check if request come from a real payment
        """
        if float(paypal_data.get('mc_gross')) != float(amt):
            logger.warning('paypal money not match')
            print('paypal money not match')
            return False
        if str(paypal_data.get('mc_currency').lower()) != str(currency):
            logger.warning('paypal currency not match')
            print('paypal currency not match')
            return False
        item_name = parse.unquote_plus(str(paypal_data.get('item_name', paypal_data.get('item_name1', ''))))
        if item_name != str(membership):
            logger.warning(f'paypal membership not match {paypal_data}')
            print(f'paypal membership not match {paypal_data}')
            return False
        paypal_item_number = str(paypal_data.get('item_number', paypal_data.get('item_number1', '')))
        paypal_item_number = paypal_item_number.split("-ELSASPEAK-")[-1]
        if paypal_item_number != str(order_no):
            logger.warning('paypal order_no not match')
            print('paypal order_no not match')
            return False
        check_signature = payment_portal.PayPalTweak.sign(f'{amt}_{order_no}_{membership}_{currency}')
        if check_signature != signature:
            logger.warning(f'paypal signature not match {amt}_{order_no}_{membership}_{currency}')
            print(f'paypal signature not match {amt}_{order_no}_{membership}_{currency}')
            return False
        return True

    def fail_case(self, request):
        country = get_ip(request)
        page_template = self.get_fail_template(country)
        return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})

    def test_case(self, request):
        country = get_ip(request)
        page_template = self.get_fail_template(country)
        return render(request, page_template, {"error_message": "Test ok"})

    def new_api(self, request, paypal_data):
        # ?amt=0.09&cc=USD&cm=no_discount&item_name=lifetime_membership&item_number=123456&st=Completed&tx=1HC88332KM942881C
        tx = request.GET.get('tx')
        amt = two_decimal_number(request.GET.get('amt'))
        order_no = request.GET.get('item_number', '').split('-ELSASPEAK-')[-1]
        membership = parse.unquote_plus(request.GET.get('item_name', ''))
        status = request.GET.get('st')
        currency = request.GET.get('cc').lower()

        signature = request.GET.get('cm')
        if not signature:
            signature = paypal_data.get('custom')
            # logger.warning(f'Paypal new lack of signature: {request.GET.dict()}')
            # raise ValueError('No signature, need to check this case')
        # if status != 'Completed':  # pending reason: unclaimed (unconfigured currency)
        #         #     logger.warning(f'Paypal fail case uncompleted: {request.GET.dict()}')
        #         #     return self.fail_case(request)
        if not paypal_data:
            logger.warning(f'empty paypal data with tx {tx}')
            return self.fail_case(request)

        if not order_no:
            paypal_item_number = str(paypal_data.get('item_number', paypal_data.get('item_number1', '')))
            paypal_item_number = paypal_item_number.split("-ELSASPEAK-")[-1]
            order_no = paypal_item_number

        if not membership:
            membership = str(paypal_data.get('item_name', paypal_data.get('item_name1', '')))
        if not self.is_match(paypal_data, amt, order_no, membership, currency, signature):
            logger.info(f'paypal_data {paypal_data}')
            logger.warning(f'Paypal fail case not matched: {request.GET.dict()}')
            return self.fail_case(request)
        if order_no:
            crm_id, session = payment_portal.PayPalTweak.get_user_info(order_no)
            try:
                _membership, phone, _, discount_code, price_reducing_code, _type, _, _amt, _currency, lead_source = \
                    payment_portal.PayooTweak.break_info(session)
            except:
                logger.exception(f'bad session {session}')
                raise ValueError(f'bad session {session}')
            discount_code = discount_code.split(',')[0]
            if _membership != membership or float(_amt) != float(amt) or _currency != currency:
                # If someone can hack the signature
                logger.warning(f'Paypal fail case not matched: {request.GET.dict()} {_membership} {_amt} {_currency}')
                if not self.check_price(discount_code, currency, amt, membership):
                    return self.fail_case(request)
            # since amount is set via form, need to check it is correct.
            # To avoid that using create-order api method (amount is set via api)
            # if price_reducing_code:
            #     usd_amount = self.convert_to_usd(amt, currency)
            #     prefix = discount_code
            #     discount_second = DiscountSecond(price_reducing_code)
            #     order_description, amount = self.get_amount_second_discount(membership,
            #                                                                 discount_second=discount_second,
            #                                                                 discount_code=discount_code,
            #                                                                 currency=currency,
            #                                                                 method='paypal',
            #                                                                 )
            #     if abs(float(amount) - float(amt)) / float(amount) > 0.01:
            #         logger.warning(f'Paypal fail case: {request.GET.dict()} discount: {discount_code} - {price_reducing_code}')
            #         return self.fail_case(request)

            # auto redeem
            auto_redeem = Subscription.get(order_id=order_no)
            if auto_redeem is not None:
                auto_redeem.tx = tx
                auto_redeem.save()

            logger.info(f'Paypal success {tx} {paypal_data} {discount_code} {price_reducing_code} {crm_id} {_type} {phone}')
            # return self.test_case(request)
            return self.success_case(request, tx, paypal_data, discount_code, price_reducing_code, crm_id, _type, phone, lead_source, order_no=order_no)
        else:
            raise ValueError('No orderNo, need to check this case')
            # TODO: Inform user to contact support or detect membership, prefix base on amt

    def is_global(self, request, paypal_data):
        # Detect if a payment is not vietnamese local payment
        # is_global = request.GET.get('is_global', False) == 'true'
        # if not is_global:
        #     country = get_country(request)
        #     payment_country = paypal_data.get('residence_country')
        #     if country.lower() != 'vn' and payment_country.lower() != 'vn':
        #         is_global = True
        #
        # return is_global
        return True  # 1/12/2021 VN remove paypal method

    def rerun_success_case(self, request, tx, paypal_data):
        is_global = self.is_global(request, paypal_data)
        device = get_device(request)
        # user info
        amt = float(paypal_data['mc_gross'])
        currency = paypal_data['mc_currency'].lower()
        first_name = paypal_data['first_name']
        last_name = paypal_data['last_name']
        customer_email = 'EMAIL'  # paypal_data['payer_email'].replace('%40', '@') can not expose user info
        customer_country = paypal_data['residence_country']
        # No need to check auto_redeem
        try:
            first_name = urllib.parse.unquote(first_name)
            last_name = urllib.parse.unquote(last_name)
        except Exception as e:
            logger.debug("unquote names failed: ", e)

        name = self.get_name(customer_country)  # (first_name + ' ' + last_name).replace('+', ' ')
        page_template = self.get_template(customer_country)

        # voucher_list = self.list_from_dict(self.get_voucher_dict(tx))
        voucher_list = self.get_voucher_list(tx)
        return render(request, page_template,
                      {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                       'discount_code': '', 'method': 'paypal', 'lead_source': '', 'transaction_id': tx,
                       'amt': amt, 'currency': currency.upper(), 'is_global': is_global})

    def success_case(self, request, tx, paypal_data, discount_code, price_reducing_code, crm_id, _type, phone, lead_source, order_no=''):
        is_global = self.is_global(request, paypal_data)
        device = get_device(request)
        # user info
        amt = float(paypal_data['mc_gross'])
        membership = parse.unquote_plus(paypal_data.get('item_name') or paypal_data.get('item_name1'))
        currency = paypal_data['mc_currency'].lower()
        logger.debug("membership: %s currency %s" % (membership, currency))

        first_name = paypal_data['first_name']
        last_name = paypal_data['last_name']
        customer_email = paypal_data['payer_email'].replace('%40', '@')
        customer_country = paypal_data['residence_country']
        quantity = paypal_data.get('quantity', 1)  # quantity1 - hacker can set it higher than 1?
        # TODO: check quantity vs total

        try:
            first_name = urllib.parse.unquote(first_name)
            last_name = urllib.parse.unquote(last_name)
        except Exception as e:
            logger.debug("unquote names failed: ", e)

        name = (first_name + ' ' + last_name).replace('+', ' ')
        # send voucher
        page_template = self.get_template(customer_country)

        usd_amount = self.convert_to_usd(amt, currency)
        discount_percent = self.get_discount_percent(discount_code, currency, amt, membership)
        prefix = discount_code
        voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, prefix, usd_amount,
                                             method=PAYPAL_METHOD, price_reducing_code=price_reducing_code,
                                             lead_source=lead_source)
        # print(f"voucher_dict {voucher_dict}")
        # prefix = discount_code if discount_code != 'TELVI' else 'TELVI01'
        # prefix = prefix if prefix != 'APPVI' else 'APPVI01'
        self.code_applied(price_reducing_code)

        _membership_amount = usd_amount
        for _membership, voucher_list in voucher_dict.items():
            if phone and customer_country == 'VN' and discount_code != 'SUBSCRIPT':
                fpt.send_to_fpt(name, customer_email, voucher_list, phone, str(_membership), 'PAYPAL')
        if len(list(voucher_dict.keys())) > 1:
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
        else:
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
        # print(f"voucher_list {voucher_list}")

        self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, discount_code, membership)
        formatted_date = datetime.datetime.now().strftime("%Y-%m-%d")
        package_dict = self.get_package_dict(membership, discount_code, currency, price_reducing_code, voucher_dict)
        # print(f'package_dict {package_dict}')
        self.post_to_rev_tracking_global(tx, discount_percent, voucher_list, customer_email, discount_code,
                                  membership, _membership_amount, formatted_date=formatted_date, device=device,
                                  price_reducing_code=price_reducing_code, package_dict=package_dict, lead_source=lead_source)
        self.post_to_gsheet_global(tx, discount_percent, voucher_list, customer_email, discount_code,
                            membership, _membership_amount, formatted_date=formatted_date, device=device,
                            price_reducing_code=price_reducing_code, package_dict=package_dict, lead_source=lead_source)

        # auto redeem
        is_auto_redeem = self.auto_redeem(crm_id, voucher_dict, order_no, membership)
        if is_auto_redeem and customer_country == 'VN':
            page_template = 'vn/subscribes/thankyou.html'

        self.send_email(name, customer_email, voucher_list, discount_code, customer_country, is_auto_redeem=is_auto_redeem)

        self.save_payment(crm_id, lead_source, 'paypal',
                          user_info={'name': name, 'email': customer_email, 'phone': phone,
                                     'type': _type, 'country': customer_country},
                          payment_info={'data': paypal_data},
                          discount_info={'voucher': voucher_list, 'membership': membership, 'amount': usd_amount,
                                         'currency': 'USD',
                                         'discount_code': discount_code, 'price_reducing_code': price_reducing_code},
                          campaign_info={})
        _vn_tracking = {}
        if not crm_id.startswith(settings.NON_ZOHO_PREFIX):
            _vn_tracking = {"data_layer_id": crm_id, "data_layer_amount": amt}
            is_global = False
            if _type == 'DEAL':
                zoho.update_payment_deal_on_zoho(crm_id, voucher_list, 'PAYPAL')
            else:
                vnd_amount = self.convert_usd_to_vnd(usd_amount)
                zoho.convert_lead_to_deal(crm_id, 'Paypal', vnd_amount, name, voucher_list)
        # TODO: get utm_medium from LeadsGlobal
        data_lead_global = {}
        query_dict = {}
        if lead_source == 'AFF' or lead_source == 'AFFSHAREASALE':
            try:
                discount_price, list_price = DiscountFirst(discount_code, currency).get_price_info(amt, membership)
            except:
                discount_price, list_price = 0, 0
            self.update_lead_global(membership, crm_id, tx, paypal_data, discount_price, list_price, price_reducing_code, voucher_list)

            # filter data lead from crm_id
            try:
                lead_by_crm = LeadsGlobal.objects.filter(crm_id=crm_id).get()
                if lead_by_crm and lead_by_crm.data:
                    data_lead_global = lead_by_crm.data
            except Exception as e:
                logger.warning(f"get LeadsGlobal by crm is not found {str(e)}")
                pass
        else:
            try:
                tracking_data = self.get_web_tracking_data(crm_id)
                logger.info(f'query_dict {tracking_data} {crm_id}')
                if tracking_data and tracking_data.get('query_dict'):
                    query_dict = tracking_data.get('query_dict')
            except Exception as e:
                logger.warning(f"get get_web_tracking_data {str(e)}")
                pass

        return render(request,
                      page_template,
                      {"voucher_list": voucher_list,
                       "customer_email": customer_email, 'name': name, 'discount_code': discount_code, 'method': 'paypal',
                       'lead_source': lead_source, 'transaction_id': tx, 'amt': amt, 'currency': currency.upper(),
                       'data_lead_global': data_lead_global, 'query_dict': query_dict,
                       "is_auto_redeem": is_auto_redeem, 'is_global': is_global,
                       **_vn_tracking}
                      )

    @pf.run_async_in_thread
    def update_lead_global(self, membership, crm_id, tx, paypal_data, discount_price, list_price, price_reducing_code, voucher_list):
        voucher = ', '.join(voucher_list)
        LeadsGlobal.objects.filter(crm_id=crm_id).update(paypal_tx=tx[:30], paypal_data=paypal_data,
                                                         list_price=list_price, discount_price=discount_price,
                                                         discount_second_code=price_reducing_code,
                                                         voucher=voucher[:30], membership=membership)


@log_api_method_paypal
class PayPal(NewPayPal):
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
                'ALL_PREFIX': (21.50, 75, 23.99, 26.99, 27.38, 29.99, 43.00, 52.99, 34.35, 35.99, 59.99, 38.56, 55.99, 53.02, 128.12, 35.10)
            },
            'thb': {
                'ALL_PREFIX': (1599, 1439, 1399, 1289, 799),
                'BDSEACTH': (1599, 1399, 799),
                'BDUNYTH': (1599, 1289, 799),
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
                'ALL_PREFIX': (6.50, 8.99, 8.09, 12.46, 11.49, 9.99, 16.84),
            },
            'thb': {
                'ALL_PREFIX': (519, 439, 389,),
                'BDSEACTH': (519, 439),
                'BDUNYTH': (519, 389),
            },
        },
        'one_month_credit': {
            'usd': {
                'ALL_PREFIX': (7.01,),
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

    def new_get_discount_percent(self, membership, amt, currency='usd', prefix='ALL_PREFIX'):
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
        tx = request.GET.get('tx')
        if not tx:
            return self.fail_case(request)

        response_status, paypal_data = self.get_paypal_data(tx)
        status = request.GET.get('st')
        # if status == 'Pending' or paypal_data.get('payment_status') == 'Pending':
        if paypal_data.get('payment_status') == 'Pending':
            # if settings.ENVIRON == 'PROD':
            #     email.send_mail_async(settings.ADMIN_MAILS,
            #                           'Pending Payment',
            #                           f'Request: {request.META.get("RAW_URI")} \n \nData: {paypal_data}')
            self.saving_pending_payment(tx, request.META.get("RAW_URI", request.path), paypal_data)

        if not paypal_data or response_status != 'SUCCESS':
            # NOTE: paypal_data become unavailable after few days
            # TODO: inform user to contact support
            logger.warning(f'/paypal1 empty data with tx {tx}')
            return self.fail_case(request)
        if paypal_data.get('receiver_id') != settings.MERCHANT_ID:
            email.send_mail_async(settings.ADMIN_MAILS, 'paypal case need to check receiver_id',
                                  f'{paypal_data} {request.GET.dict()}')
            return self.fail_case(request)

        logger.info(f'/paypal1 tx: {tx} data: {paypal_data}')
        try:
            voucher_created = self.check_voucher_created(tx)
            if voucher_created:
                # TODO: inform user to check their email instead of render result
                logger.warning(f'Rerun paypal {request.GET.dict()}')
                return self.rerun_success_case(request, tx, paypal_data)
        except Exception as e:
            raise

        if paypal_data.get('custom'):
            return self.new_api(request, paypal_data)
        item_number = request.GET.get('item_number')
        if not item_number:
            logger.warning(f'Paypal return url without item_number {request.GET.dict()}')
            item_number = paypal_data.get('item_number')
        if item_number:
            if request.GET.get('item_name') in PACKAGES or request.GET.get('cm') or \
                    '-ELSASPEAK-' in item_number or \
                    settings.NON_ZOHO_PREFIX in item_number or \
                    PayPalTweak.paypal_sign in item_number:
                # Paypal using new method
                logger.info('user pay with new paypal method')
                return self.new_api(request, paypal_data)
        else:
            logger.error(f'Paypal data do not have item_number {paypal_data}')
            email.send_mail_async(settings.ADMIN_MAILS, 'paypal case need to check item_number',
                                  f'{paypal_data} {request.GET.dict()}')

        # OLD paypal method
        discount_code = item_number
        if not discount_code:
            raise ValueError(f'Paypal old no campaign: {paypal_data} {request.GET.dict()}')
            # TODO: list all campaign to check

        device = get_device(request)
        transaction_fields = paypal_data
        # extract transaction fields
        amt = float(transaction_fields['mc_gross'])
        membership, currency = self.get_membership_currency(amt, discount_code)
        logger.debug("membership: %s currency %s" % (membership, currency))
        if str(paypal_data.get('mc_currency').lower()) != str(currency):
            raise UnimplementedPrice(f'price {amt} is not set with {paypal_data.get("mc_currency")}')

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
        is_global = self.is_global(request, paypal_data)

        try:
            first_name = urllib.parse.unquote(first_name)
            last_name = urllib.parse.unquote(last_name)
        except Exception as e:
            logger.debug("unquote names failed: ", e)

        name = (first_name + ' ' + last_name).replace('+', ' ')

        page_template = self.get_template(customer_country)
        quantity = transaction_fields['quantity']
        usd_amount = self.convert_to_usd(amt, currency)

        discount_percent = self.old_get_discount_percent(membership, usd_amount)
        # group discount (family appspecial-cd4, stopped)
        if discount_code == 'APPVI03' and amt == 128.12:
            quantity = 5
            membership = "one_year_credit"
            usd_amount = round(usd_amount / 5, 2)

        # NOTE: below function already check for promotion like buy 1 get 1, look at it if you want
        # to implement something like that
        voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, discount_code, usd_amount, method='paypal')
        _membership_amount = usd_amount
        if len(list(voucher_dict.keys())) > 1:
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
        else:
            voucher_list = self.list_from_dict(voucher_dict)
        self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, discount_code, membership)
        formatted_date = datetime.datetime.now().strftime("%Y-%m-%d")
        package_dict = self.get_package_dict(membership, discount_code, currency, '', voucher_dict)
        self.post_to_rev_tracking_global(tx, discount_percent, voucher_list, customer_email, discount_code,
                                  membership, _membership_amount, formatted_date=formatted_date, device=device,
                                  package_dict=package_dict)
        self.post_to_gsheet_global(tx, discount_percent, voucher_list, customer_email, discount_code,
                            membership, _membership_amount, formatted_date=formatted_date, device=device,
                            package_dict=package_dict)
        self.send_email(name, customer_email, voucher_list, discount_code, customer_country)
        self.save_payment(f'HOSTED_PAYPAL_BUTTON_{tx}', '', 'hosted_paypal_button',
                          user_info={'name': name, 'email': customer_email, 'country': customer_country},
                          payment_info={'data': paypal_data},
                          discount_info={'voucher': voucher_list, 'membership': membership, 'amount': usd_amount,
                                         'currency': 'USD',
                                         'discount_code': discount_code},
                          campaign_info={})
        # name = self.get_name(customer_country)
        # customer_email = 'EMAIL'
        return render(request, page_template,
                      {"voucher_list": voucher_list,
                       "customer_email": customer_email, 'name': name, 'discount_code': discount_code,
                       'method': 'paypal', 'is_global': is_global})


@log_api_method
class AdyenNotify(BasePaymentViewVN):
    def post(self, request):
        return HttpResponse('[accepted]')


@log_api_method
class PaypalNotify(NewPayPal):
    def post(self, request):
        data = request.POST.dict()
        tx = data.get('txn_id')
        response_status, paypal_data = self.get_paypal_data(tx)
        if paypal_data.get('payment_status') == 'Pending':
            self.saving_pending_payment(tx, request.META.get("RAW_URI", request.path), paypal_data)

        if not paypal_data or response_status != 'SUCCESS':
            return HttpResponse('[accepted]')

        if paypal_data.get('receiver_id') != settings.MERCHANT_ID:
            logger.warning(f'paypal case need to check receiver_id: {paypal_data}')
            email.send_mail_async(settings.ADMIN_MAILS, 'paypal case need to check receiver_id',
                                  f'{paypal_data} {request.POST.dict()}')
            return HttpResponse('[accepted]')

        issue = None
        agent = request.META.get('HTTP_USER_AGENT')
        if agent and agent != 'PayPal IPN ( https://www.paypal.com/ipn )':
            logger.warning(f'paypal case need to check agent: {agent} {data}')
            email.send_mail_async(settings.ADMIN_MAILS, 'paypal case need to check agent',
                                  f' {agent} {data}')
            issue = 'agent'

        if float(paypal_data['mc_gross']) <= 0:
            # refund case
            # TODO: save but mark as refund (or refund table)
            return HttpResponse('[accepted]')
        payer_email = paypal_data.get('payer_email')
        item_number = paypal_data.get('item_number')
        signature = paypal_data.get('custom')
        order_no = None
        crm_id, session = None, None
        session_breakdown = {}
        if item_number:
            order_no = item_number.split('-ELSASPEAK-')[-1]
            if order_no:
                crm_id, session = payment_portal.PayPalTweak.get_user_info(order_no)
                try:
                    _membership, phone, _email, discount_code, price_reducing_code, _type, _name, _amt, _currency, lead_source = \
                        payment_portal.PayooTweak.break_info(session)
                    session_breakdown = {
                        'membership': _membership,
                        'phone': phone,
                        'email': _email,
                        'discount_code': discount_code,
                        'price_reducing_code': price_reducing_code,
                        'type': _type,
                        'name': _name,
                        'amt': _amt,
                        'currency': _currency,
                        'lead_source': lead_source
                    }
                    if not self.is_match(paypal_data, _amt, order_no, _membership, _currency, signature):
                        logger.warning(f'Paypal fail case not matched: {paypal_data}')
                        email.send_mail_async(settings.ADMIN_MAILS, 'paypal case need to check matching',
                                              f'{paypal_data}')
                        issue = 'matching'

                except:
                    raise ValueError(f'bad session {session}')
            else:
                issue = 'order_no'
        else:
            issue = 'item_number'

        PaypalPayment.get_or_create(transaction_id=tx, issue=issue,
                                    email=payer_email, item_number=item_number,
                                    order_no=order_no, crm_id=crm_id, session=session,
                                    session_breakdown=session_breakdown,
                                    data=paypal_data)
        return HttpResponse('[accepted]')


class Fundiin(BasePaymentViewVN):
    def get(self, request):
        # Thank you
        page_template = 'pages/payment/fundiin-vn.html'

        order_no = request.GET.get('o', '')
        if order_no != '':
            message = f"Đăng ký trả góp thành công. Yêu cầu của bạn [Mã đơn: {order_no}] đang được xử lý. " \
                      f"Chúng tôi sẽ gửi thông tin kích hoạt qua email và số điện thoại của bạn sau khi bạn thanh toán thành công"
        else:
            message = "Đăng ký trả góp không thành công. Hãy liên hệ bộ phân chăm sóc để được hỗ trợ"
        return render(request, page_template, {
            "message": message,
            "method": "Fundiin",
            "amt": request.GET.get('amount', 0),
            "currency": request.GET.get('currency', 'VND').upper(),
        })

    def fudiin_success_payment(self, order):
        # Send voucher to user
        order_no = order.order_id
        crm_id = order.crm_id
        _type = order.type
        customer_name = order.name
        customer_country = 'VN'
        discount_code = order.discount_code
        lead_source = order.lead_source
        vnd_amount = order.price
        membership = order.membership
        price_reducing_code = order.second_discount_code
        customer_email = order.email
        phone = order.phone
        quantity = 1
        device = ''
        payment_info = {'order_no': order_no, 'status': order.payment_status_meaning,
                        'tag': order.tag}
        method = 'FUNDIIN'
        v = self.success_payment(order_no, crm_id, _type, customer_name, customer_country, customer_email, phone,
                                 lead_source, discount_code, price_reducing_code, membership, quantity,
                                 vnd_amount, 'vnd',
                                 device, method, payment_info)
        try:
            if v:
                order.voucher = ','.join(v)
                order.save()
        except:
            logger.exception('Fundiin - save voucher to db failed!')


@log_api_method
class PayooNotify(BasePaymentViewVN):
    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: from payoo portal
        :return:
        """
        country = get_ip(request)
        page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)

        order_no = request.GET.get('order_no', '')
        if order_no == '':
            logger.warning('Thankyou payoo is missing order_no')
            return render(request, fail_template,
                          {"error_message": "Your payment did not go through. Please try again"})

        crm_id, session = payment_portal.PayooTweak.get_user_info(order_no)
        session = request.GET.get('session', session)
        transaction_status = request.GET.get('status', '')
        checksum = request.GET.get('checksum', '')
        total_amount = request.GET.get('totalAmount', '')

        payoo_key = settings.PAYOO_KEY
        string_check = '%s%s.%s.%s' % (payoo_key, session, order_no, transaction_status)
        payoo_checksum = hashlib.sha512(string_check.encode()).hexdigest()

        if checksum != payoo_checksum:
            logger.warning('Thankyou payoo wrong checksum {checksum} compare with {payoo_checksum} generated from {string_check}')
            return render(request, fail_template,
                          {"error_message": "Your payment did not go through. Please try again"})

        if transaction_status == '1':
            _ = payment_portal.PayooTweak.break_info(session)
            try:
                membership, phone, customer_email, discount_code, price_reducing_code, data_type, name = _[:7]
                lead_source = _[7]
                if lead_source == 'CB_Direct':
                    return redirect('https://m.me/elsaspeakvn?ref=thank-you')
            except (ValueError, IndexError):
                logger.info(f'Old payoo payment {_}')
                return render(request, fail_template,
                              {"error_message": "Your payment did not go through. Please try again"})
            try:
                self.wait_for_voucher(order_no)
            except:
                logger.exception('wait_for_voucher on payoo thankyou api')
                return render(request, fail_template,
                              {"error_message": "Sorry, system timeout. Please contact us if you need support!"})

            if discount_code == 'SUBSCRIPT':
                # wait for subsciption and show result if success, return voucher for manual redeem if false
                try:
                    self.wait_for_auto_redeem(order_no)
                    page_template = 'vn/subscribes/thankyou.html'
                    return render(request, page_template,
                                  {
                                      "amt": total_amount, "currency": "VND",
                                      "facebook_pixel": ["325175681738700"],
                                      "data_layer_id": crm_id, "data_layer_amount": total_amount,
                                      "method": "payoo"
                                  })
                except:
                    logger.exception('wait_for_auto_redeem on payoo thankyou api')

            voucher_list = self.get_voucher_list(order_no)
            # voucher_list = self.list_from_dict(self.get_voucher_dict(tx), True, 'vi')
            name = 'quý khách hàng'
            customer_email = 'EMAIL'
            return render(request, page_template,
                          {
                              "voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                              "discount_code": discount_code, "is_auto_redeem": False,
                              "amt": total_amount, "currency": "VND",
                              "facebook_pixel": ["325175681738700"],
                              "data_layer_id": crm_id, "data_layer_amount": total_amount,
                              "method": "payoo",
                          })
        else:
            return render(request, fail_template,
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
                # TODO refactor this
                orderDetail = data['shops']['shop']
                strData = '%s|%s|%s' % (
                    settings.PAYOO_KEY, data['PaymentMethod'], data['State'])
                if 'session' in orderDetail:
                    strData = '%s|%s' % (strData, orderDetail['session'])
                    del orderDetail['session']
                if 'customer' in orderDetail:
                    del orderDetail['customer']
                if 'ShippingDays' not in keyFields:
                    del orderDetail['order_ship_days']
                for k, v in orderDetail.items():
                    if k == 'order_description':
                        v = urllib.parse.unquote_plus(v)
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
                    crm_id, session = payment_portal.PayooTweak.get_user_info(order_no)
                    transaction_status = data['PaymentNotification']['State']
                    total_amount = PaymentNotification['order_cash_amount']
                    session = PaymentNotification.get('session', session)
                    customer_name = PaymentNotification.get('customer', {}).get('name', '')
                else:  # pay at store
                    PaymentNotification = data['PaymentNotification']

                    order_no = PaymentNotification['OrderNo']
                    crm_id, session = payment_portal.PayooTweak.get_user_info(order_no)
                    transaction_status = data['PaymentNotification']['State']
                    total_amount = PaymentNotification['OrderCashAmount']
                    customer_name = ''
            except Exception as e:
                logger.exception("/notify_payoo: Get PaymentNotification from {}".format(data))
                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})

            dataHash = self.make_payoo_hash(data['PaymentNotification'], keyFields)

            payoo_checksum = hashlib.sha512(dataHash.encode()).hexdigest()

            if payoo_checksum.upper() != signature:
                logger.warning(f"/notify_payoo: Invalid signature {payoo_checksum.upper()}, correct is {signature}")
                if data['PaymentNotification'].get('PaymentMethod') == 'QRCODE':
                    return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
                return render(request, 'pages/payoo.html', {'error_message': 'Invalid signature'})
            try:
                voucher_created = self.check_voucher_created(order_no)
            except Exception as e:
                logger.exception("/notify_payoo: check_voucher_created {}".format(order_no))
                voucher_created = False

            if transaction_status == 'PAYMENT_RECEIVED':
                vnd_amount = total_amount
                total_amount = self.convert_to_usd(total_amount, 'vnd')

                _ = payment_portal.PayooTweak.break_info(session)
                try:
                    membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
                    lead_source = _[7]
                except (ValueError, IndexError):
                    logger.info(f'Old payoo payment {_}')
                    return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
                if not customer_name:
                    customer_name = name
                customer_country = 'VN'

                quantity = 1
                if not discount_code:
                    discount_code = 'TELVI'
                discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))

                if not voucher_created:
                    self.code_applied(price_reducing_code)
                    voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, discount_code,
                                                         total_amount, price_reducing_code=price_reducing_code,
                                                         method='payoo', lead_source='')
                    # discount_code = f'{discount_code}PA' if discount_code != "" else 'TELVIPA'
                    now = datetime.datetime.now()
                    formatted_date = now.strftime("%Y-%m-%d")
                    month = now.strftime("%m")

                    is_auto_redeem = False
                    if discount_code == 'SUBSCRIPT':
                        is_auto_redeem = self.auto_redeem(crm_id, voucher_dict, order_no, membership)

                    if not is_auto_redeem:
                        self.send_email(customer_name, customer_email, self.list_from_dict(voucher_dict, True, 'vi'),
                                        discount_code, customer_country, **self.bonus(price_reducing_code, membership=membership))

                        for _membership, voucher_list in voucher_dict.items():
                            fpt.send_to_fpt(customer_name, customer_email, voucher_list,
                                            phone, str(_membership), 'PAYOO')
                    _membership_amount = total_amount
                    if len(list(voucher_dict.keys())) > 1:
                        voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
                    else:
                        voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
                        # voucher_list = self.list_from_dict(voucher_dict)
                    self.post_to_dynamodb(order_no, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))
                    package_dict = self.get_package_dict(membership, discount_code, 'vnd', price_reducing_code, voucher_dict)
                    self.post_to_rev_tracking_vietnam(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                                              str(membership), _membership_amount, device, phone, 'PAYOO',
                                              formatted_date=formatted_date, month=month,
                                              price_reducing_code=price_reducing_code, package_dict=package_dict,
                                              lead_source=lead_source, order_id=order_no)
                    self.post_to_gsheet_vietnam(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                                        str(membership), _membership_amount, device, phone, 'PAYOO',
                                        formatted_date=formatted_date, month=month,
                                        price_reducing_code=price_reducing_code, package_dict=package_dict,
                                        lead_source=lead_source, order_id=order_no)

                    self.save_payment(crm_id, lead_source, 'payoo',
                                      user_info={'name': name, 'email': customer_email, 'phone': phone,
                                                 'type': _type, 'country': customer_country},
                                      payment_info={'data': {'data': data, 'keyFields': keyFields,
                                                             'signature': signature}},
                                      discount_info={'voucher': voucher_list, 'membership': membership,
                                                     'amount': total_amount, 'currency': 'USD',
                                                     'discount_code': discount_code,
                                                     'price_reducing_code': price_reducing_code,
                                                     'vnd': vnd_amount},
                                      campaign_info={})
                    if _type == 'DEAL':
                        zoho.update_payment_deal_on_zoho(crm_id, voucher_list, 'PAYOO')
                    else:
                        zoho.convert_lead_to_deal(crm_id, 'Payoo', vnd_amount,
                                                  customer_name, voucher_list)

                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
            else:
                logger.warning("/notify_payoo: Invalid signature")
                return render(request, 'pages/payoo.html', {'error_message': 'Invalid signature'})  # Payoo will retry
                # return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
        except:
            logger.exception("/notify_payoo: POST {}".format(dict(request.POST)))  # Payoo will retry, slack will log
            # return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})

    def gen_voucher_for_new_case(self, order_no, crm_id, membership, quantity, discount_percent, discount_code,
                                 total_amount, vnd_amount, price_reducing_code, lead_source,
                                 customer_name, phone, customer_email, device="!iPhone",
                                 _type="LEAD", country="VN", data={}, signature='', keyFields=''):
        self.code_applied(price_reducing_code)
        voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, discount_code,
                                             total_amount, price_reducing_code=price_reducing_code,
                                             method='payoo', lead_source='')
        # discount_code = f'{discount_code}PA' if discount_code != "" else 'TELVIPA'
        now = datetime.datetime.now()
        formatted_date = now.strftime("%Y-%m-%d")
        month = now.strftime("%m")

        is_auto_redeem = False
        if discount_code == 'SUBSCRIPT':
            is_auto_redeem = self.auto_redeem(crm_id, voucher_dict, order_no, membership)

        if not is_auto_redeem:
            self.send_email(customer_name, customer_email, self.list_from_dict(voucher_dict, True, 'vi'),
                            discount_code, country, **self.bonus(price_reducing_code, membership=membership))

            for _membership, voucher_list in voucher_dict.items():
                fpt.send_to_fpt(customer_name, customer_email, voucher_list,
                                phone, str(_membership), 'PAYOO')
        _membership_amount = total_amount
        if len(list(voucher_dict.keys())) > 1:
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
        else:
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
            # voucher_list = self.list_from_dict(voucher_dict)
        self.post_to_dynamodb(order_no, discount_percent, voucher_list, customer_email, str(discount_code),
                              str(membership))
        package_dict = self.get_package_dict(membership, discount_code, 'vnd', price_reducing_code, voucher_dict)
        self.post_to_rev_tracking_vietnam(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                                  str(membership), _membership_amount, device, phone, 'PAYOO',
                                  formatted_date=formatted_date, month=month,
                                  price_reducing_code=price_reducing_code, package_dict=package_dict,
                                  lead_source=lead_source, order_id=order_no)
        self.post_to_gsheet_vietnam(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                            str(membership), _membership_amount, device, phone, 'PAYOO',
                            formatted_date=formatted_date, month=month,
                            price_reducing_code=price_reducing_code, package_dict=package_dict,
                            lead_source=lead_source, order_id=order_no)

        self.save_payment(crm_id, lead_source, 'payoo',
                          user_info={'name': customer_name, 'email': customer_email, 'phone': phone,
                                     'type': _type, 'country': country},
                          payment_info={'data': {'data': data, 'keyFields': keyFields,
                                                 'signature': signature}},
                          discount_info={'voucher': voucher_list, 'membership': membership,
                                         'amount': total_amount, 'currency': 'USD',
                                         'discount_code': discount_code,
                                         'price_reducing_code': price_reducing_code,
                                         'vnd': vnd_amount},
                          campaign_info={})
        if _type == 'DEAL':
            zoho.update_payment_deal_on_zoho(crm_id, voucher_list, 'PAYOO')
        else:
            zoho.convert_lead_to_deal(crm_id, 'Payoo', vnd_amount,
                                      customer_name, voucher_list)


@log_api_method
class MojoReturn(BasePaymentView):
    _tweak = MojoTweak
    _method = settings.INSTAMOJO_METHOD
    _country_code = 'IN'
    _default_currency = 'INR'

    # OPTIONS: handle voucher at GET or POST? Depend on which request come first. According to log dna:
    # May 25 04:33:53 [elsawebsite.utils.throttling:33] [RAW_URI: /payment/notify_mojo]
    # May 25 04:33:58 [elsawebsite.utils.throttling:33] [RAW_URI: /payment/new-payment/thank-you/mojo?
    # OPTION 1 [first choose]: handle on GET (better user experience),
    # POST to save payment and run cron to re-check (like handling paypal)
    # - but paypal also wait few seconds before redirecting)
    # OPTION 2 [best - final]: POST handle, like payoo, momo, GET wait for voucher -> dynamo issue (-> cache)
    # TODO: know which request came first and then let the later request bypass/waiting

    def get_order_no(self, _id, payment_info):
        # unique id on dynamodb table
        return self._tweak.build_order_no(_id)

    def payment_info_checking(self, payment_info):
        if payment_info and payment_info.get('success') \
                and payment_info.get('payment_request', {}).get('status') == 'Completed':
            return True

    def handle_voucher(self, payment_request_id, payment_info):
        if self.payment_info_checking(payment_info):
            payments = payment_info.get('payment_request', {}).get('payments')
            if len(payments) > 0:
                payment = payments[0]
            else:
                payment = {}
            quantity = 1
            device = ''
            method = self._method
            # customer_name = payment_info.get('payment_request', {}).get('buyer_name') or payment.get(
            #     'buyer_name') or 'Mr/Ms'
            customer_name = payment.get('buyer_name') or 'Mr/Ms'
            # customer_email = payment_info.get('payment_request', {}).get('email') or payment.get('buyer_email') \
            #                  or 'Missing Email'

            customer_email = payment.get('buyer_email') or 'Missing Email'
            phone = payment.get('buyer_phone') or ''
            amount = payment_info.get('payment_request', {}).get('amount')
            if amount != payment.get('amount'):
                logger.warning(f'mojo case need to check status: {payment_info}')
                email.send_mail_async(settings.ADMIN_MAILS, 'mojo case need to check amount', f'{payment_info}')
            currency = payment_info.get('payment_request', {}).get('currency') or payment.get('currency') \
                       or self._default_currency

            order_no = self.get_order_no(payment_request_id, payment_info)
            crm_id, membership, phone, c_email, discount_code, price_reducing_code, data_type, name, lead_source = \
                self._tweak.get_user_info(order_no)
            voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                                customer_email, phone,
                                                lead_source, discount_code, price_reducing_code, membership,
                                                quantity,
                                                float(amount), currency.lower(),
                                                device, method, payment_info)
            return voucher_list
        return []

    def GET_checking(self, payment_info):
        return self.payment_info_checking(payment_info)

    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: from momo portal
        :return:
        """
        country = get_ip(request)
        page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)
        payment_id = request.GET.get('payment_id')
        payment_status = request.GET.get('payment_status')
        payment_request_id = request.GET.get('payment_request_id')
        if not payment_id:
            return render(request, fail_template,
                          {"error_message": "Your payment did not go through. Please try again"})
        try:
            payment_info = payment_portal.get_mojo_payment(payment_request_id)
            # May 26 (Louis): move handling voucher from GET to POST
            # voucher_list = self.handle_voucher(payment_request_id, payment_info)
            if self.GET_checking(payment_info):
                try:
                    order_no = self.get_order_no(payment_request_id, payment_info)
                    self.wait_for_voucher(order_no)
                except:
                    logger.exception('wait_for_voucher on payoo thankyou api')
                    return render(request, fail_template,
                                  {"error_message": "Sorry, system timeout. Please contact us if you need support!"})
                voucher_list = self.get_voucher_list(order_no)
                if voucher_list:
                    payments = payment_info.get('payment_request', {}).get('payments')
                    if len(payments) > 0:
                        payment = payments[0]
                    else:
                        payment = {}
                    customer_name = payment_info.get('payment_request', {}).get('buyer_name') or payment.get(
                        'buyer_name') or ''
                    customer_email = 'EMAIL'
                    return render(request, page_template,
                                  {"voucher_list": voucher_list, "customer_email": customer_email, 'name': customer_name,
                                   'discount_code': 'ELSA INDIA', "is_auto_redeem": False, "method": "instamojo"})
            else:
                pass

        except:
            logger.exception('MojoReturn get')
            pass
        return render(request, fail_template,
                      {"error_message": "Your payment did not go through. Please try again"})


@log_api_method
class MojoNotify(MojoReturn):
    def post(self, request):
        data = request.POST.dict()
        # [HTTP_CF_CONNECTING_IP None] |
        # [HTTP_X_FORWARDED_FOR: 13.234.252.41, 10.21.1.221] |
        # [AGENT: Instamojo-Webhook/1.0] (stag: [AGENT: python-requests/2.24.0]) ->TODO: UNDO RELEASING CLOUDFLARE RULE
        # {'amount': '499.00', 'buyer': 'sikha4work@gmail.com', 'buyer_name': 'Sikha Chakraborty',
        #  'buyer_phone': '+918392059201', 'currency': 'INR', 'fees': '9.48',
        #  'longurl': 'https://www.instamojo.com/@elsain/6930efd7666d46bf8832668ef92bdfb5',
        #  'payment_id': 'MOJO3420981880303025', 'payment_request_id': '6930efd7666d46bf8832668ef92bdfb5',
        #  'purpose': 'one_month_credit', 'shorturl': 'https://imjo.in/eXwHb6', 'status': 'Credit',
        #  'mac': 'deb4cb93ff76cee3f063481bea2a6c6ef23147dd'}
        # TODO: save and create cronjob
        payment_request_id = data.get('payment_request_id')
        payment_info = payment_portal.get_mojo_payment(payment_request_id)  # To avoid being hacked - find payment info
        issue = None
        # May 26 (Louis): move handling voucher from GET to POST
        voucher_list = self.handle_voucher(payment_request_id, payment_info)
        logger.info(f'Mojo {payment_request_id} {voucher_list}')
        if payment_info and payment_info.get('success'):
            if payment_info.get('payment_request', {}).get('status') == 'Completed':
                order_no = payment_request_id
            else:
                logger.warning(f'mojo case need to check status: {payment_info}')
                email.send_mail_async(settings.ADMIN_MAILS, 'mojo case need to check status',
                                      f'{payment_info} {data}')
                issue = payment_info.get('payment_request', {}).get('status')
            # crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source = \
            #     payment_portal.MojoTweak.get_user_info(payment_request_id)
            order_no = self.get_order_no(payment_request_id, payment_info)
            crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source = \
                self._tweak.get_user_info(order_no)
            MojoPayment.get_or_create(transaction_id=payment_request_id, issue=issue,
                                      email=payer_email, crm_id=crm_id,
                                      payment_info=payment_info,
                                      voucher=','.join(voucher_list))
        else:
            pass
        return HttpResponse('[accepted]')


@log_api_method
class XenditNotify(MojoNotify):
    _tweak = XenditTweak
    _method = settings.XENDIT_METHOD
    _country_code = 'ID'
    _default_currency = 'IDR'

    def payment_info_checking(self, payment_info):
        if payment_info and payment_info.get('status') in ('PAID', 'SETTLED'):
            return True

    def handle_voucher(self, crm_id, payment_info):
        if self.payment_info_checking(payment_info):
            quantity = 1
            device = ''
            method = self._method
            customer_name = 'Mr/Ms'
            customer_email = payment_info.get('payer_email') or 'Missing Email'
            phone = ''
            amount = payment_info.get('amount')
            currency = payment_info.get('currency') or self._default_currency

            order_no = self.get_order_no(crm_id, payment_info)
            invoice_id, membership, phone, c_email, discount_code, price_reducing_code, data_type, name, lead_source = \
                self._tweak.get_user_info(order_no)
            customer_email = c_email
            customer_name = name
            voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                                customer_email, phone,
                                                lead_source, discount_code, price_reducing_code, membership,
                                                quantity,
                                                amount, currency.lower(),
                                                device, method, payment_info)
            return voucher_list
        return []

    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: crm_id
        :return:
        """
        country = get_ip(request)
        page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)
        crm_id = request.GET.get('crm_id')
        order_no = self.get_order_no(crm_id, None)
        invoice_id, membership, phone, c_email, discount_code, price_reducing_code, data_type, name, lead_source = \
            self._tweak.get_user_info(order_no)
        if not invoice_id:
            return render(request, fail_template,
                          {"error_message": "Your payment did not go through. Please try again"})
        try:
            payment_info = payment_portal.get_xendit_payment(invoice_id)
            # May 26 (Louis): move handling voucher from GET to POST
            # voucher_list = self.handle_voucher(payment_request_id, payment_info)
            if self.GET_checking(payment_info):
                try:
                    self.wait_for_voucher(order_no)
                except:
                    logger.exception('wait_for_voucher on xendit thankyou api')
                    return render(request, fail_template,
                                  {"error_message": "Sorry, system timeout. Please contact us if you need support!"})
                voucher_list = self.get_voucher_list(order_no)
                if voucher_list:
                    customer_name = name
                    customer_email = 'EMAIL'
                    return render(request, page_template,
                                  {"voucher_list": voucher_list, "customer_email": customer_email, 'name': customer_name,
                                   'discount_code': 'ELSA INDONESIA', "is_auto_redeem": False, "method": "xendit"})
            else:
                pass

        except:
            logger.exception('Xendit get')
            pass
        return render(request, fail_template,
                      {"error_message": "Your payment did not go through. Please try again"})

    def post(self, request):
        data = json.loads(request.body.decode('utf-8'))
        # [HTTP_CF_CONNECTING_IP 52.41.247.32] |
        # [HTTP_X_FORWARDED_FOR: 172.68.189.113, 10.10.1.191] |
        # [AGENT: axios/0.21.0]
        # POST: {}
        # BODY: b'{"id":"579c8d61f23fa4ca35e52da4","external_id":"invoice_123124123",
        # "user_id":"5781d19b2e2385880609791c","is_high":true,
        # "payment_method":"BANK_TRANSFER","status":"PAID","merchant_name":"Xendit",
        # "amount":50000,"paid_amount":50000,"bank_code":"PERMATA",
        # "paid_at":"2016-10-12T08:15:03.404Z","payer_email":"wildan@xendit.co",
        # "description":"This is a description",
        # "adjusted_received_amount":47500,
        # "fees_paid_amount":0,"updated":"2016-10-10T08:15:03.404Z",
        # "created":"2016-10-10T08:15:03.404Z",
        # "currency":"IDR","payment_channel":"PERMATA","payment_destination":"888888888888"}'
        # TODO: save and create cronjob
        payment_request_id = data.get('id')
        crm_id = data.get('external_id')
        payer_email = data.get('payer_email')
        payment_info = payment_portal.get_xendit_payment(payment_request_id)  # To avoid being hacked-find payment info
        order_no = self.get_order_no(crm_id, payment_info)
        issue = None
        # May 26 (Louis): move handling voucher from GET to POST
        voucher_list = self.handle_voucher(crm_id, payment_info)
        logger.info(f'Xendit {crm_id} {payment_request_id} {voucher_list}')
        if payment_info:
            if payment_info.get('status') not in ('PAID', 'SETTLED'):
                logger.warning(f'xendit case need to check status: {payment_info}')
                email.send_mail_async(settings.ADMIN_MAILS, 'xendit case need to check status',
                                      f'{payment_info} {data}')
                issue = payment_info.get('status')
            # crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source = \
            #     self._tweak.get_user_info(order_no)
            XenditPayment.get_or_create(transaction_id=payment_request_id, issue=issue,
                                        email=payer_email, crm_id=crm_id,
                                        payment_info=payment_info,
                                        voucher=','.join(voucher_list))
        else:
            pass
        return HttpResponse('[accepted]')


@log_api_method
class StripeSubNotify(XenditNotify):
    _tweak = StripeSubTweak
    _method = settings.STRIPE_METHOD

    def get(self, request):
        page_template = 'pages/payment/thank-you-stripe.html'
        is_trial = request.GET.get('is_trial', False) == 'true'
        return render(request, page_template, {
            'environ': settings.ENVIRON,
            'is_trial': is_trial,
            'method': 'stripe',
            "amt": request.GET.get('amount', 0),
            "currency": request.GET.get('currency', '').upper(),
        })

    def post(self, request):
        body = json.loads(request.body.decode('utf-8'))
        logger.info(f'[StripeSubNotify] {body}')
        event = body.get('event', '')
        data = body.get('data', {})
        payment_request_id = data.get('order_id')
        payment_info = {}
        quantity = data.get('quantity') or 1
        device = ''
        method = self._method
        phone = ''
        amount = data.get('revenue') or data.get('amount')
        currency = data.get('currency') or self._default_currency
        status = data.get('status')
        next_bill = data.get('next_bill')
        start = data.get('start')
        order_no = self.get_order_no(payment_request_id, payment_info)
        payment_info = self._tweak.get_user_info(order_no)
        if len(payment_info) > 1:
            crm_id, membership, phone, c_email, discount_code, price_reducing_code, data_type, name, lead_source = payment_info
            customer_email = c_email
            customer_name = name
            if event == 'TrialStarted':
                subject = 'Your Free Trial to Elsa Pro starts now!'
                template = 'sub-stripe-trial'
                membership_name = ''
                alternative_start_date = datetime.datetime.utcnow()
                alternative_next_billing_date = alternative_start_date + relativedelta(days=+7)
                if membership == 'one_year_credit':
                    membership_name = 'annual'
                elif membership == 'two_years_credit':
                    membership_name = '2-year'
                elif membership == 'six_months_credit':
                    membership_name = '6-month'
                elif membership == 'three_months_credit':
                    membership_name = '3-month'
                elif membership == 'one_month_credit':
                    membership_name = '1-month'
                else:
                    membership_name = '1-day'

                self.send_email_sub_stripe(customer_name, customer_email, template, subject, **{'membership': membership, 'membership_name': membership_name, 'start_trial_date': alternative_start_date.strftime("%B %d, %Y"),
                                                                                                'end_trial_date': alternative_next_billing_date.strftime("%B %d, %Y")})
            elif event == 'NewSubscription':
                subject = 'ELSA Pro Purchase Confirmation'
                template = 'sub-stripe-new'
                alternative_start_date = datetime.datetime.utcnow()
                alternative_next_billing_date = datetime.datetime.utcnow()
                if membership == 'one_year_credit':
                    alternative_next_billing_date = alternative_start_date + relativedelta(years=+1)
                elif membership == 'two_years_credit':
                    alternative_next_billing_date = alternative_start_date + relativedelta(years=+2)
                elif membership == 'six_months_credit':
                    alternative_next_billing_date = alternative_start_date + relativedelta(months=+6)
                elif membership == 'three_months_credit':
                    alternative_next_billing_date = alternative_start_date + relativedelta(months=+3)
                elif membership == 'one_month_credit':
                    alternative_next_billing_date = alternative_start_date + relativedelta(months=+1)
                else:
                    alternative_next_billing_date = alternative_start_date + relativedelta(days=+1)

                self.send_email_sub_stripe(customer_name, customer_email, template, subject,
                                           **{'currency': currency, 'next_bill_date': alternative_next_billing_date.strftime("%B %d, %Y"), 'start_date': alternative_start_date.strftime("%B %d, %Y")})

            if event in ["1stPaymentAfterFreeTrial", "NewSubscription", "Renewal"]:
                if status == 'active':
                    self.success_payment_stripe_sub(order_no, crm_id, data_type, customer_name, self._country_code,
                                                    customer_email, phone,
                                                    lead_source, discount_code, price_reducing_code, membership,
                                                    quantity,
                                                    amount, currency.lower(),
                                                    device, method, payment_info)

        return HttpResponse(json.dumps(body), content_type='application/json')


@log_api_method
class MomoReturn(BasePaymentViewVN):
    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: from momo portal
        :return:
        """
        country = get_ip(request)
        page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)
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
            return render(request, fail_template,
                          {"error_message": "Your payment did not go through. Please try again"})

        if errorCode == '0':
            _ = payment_portal.MomoTweak.break_info(requestId)
            try:
                membership, phone, customer_email, discount_code, price_reducing_code, data_type, name = _[:7]
                lead_source = _[7]
                if lead_source == 'CB_Direct':
                    return redirect('https://m.me/elsaspeakvn?ref=thank-you')
            except ValueError:
                logger.warning(f'Old payoo payment {_}')
                return render(request, fail_template,
                              {"error_message": "Your payment did not go through. Please try again"})
            name = extraData
            crm_id = payment_portal.MomoTweak.get_user_info(order_id)
            try:
                self.wait_for_voucher(order_id)
            except:
                logger.exception('wait_for_voucher on momo thankyou api')
                return render(request, fail_template,
                              {"error_message": "Sorry, system timeout. Please contact us if you need support!"})

            if discount_code == 'SUBSCRIPT':
                # wait for subsciption and show result if success, return voucher (manual redeem) if false
                try:
                    self.wait_for_auto_redeem(order_id)
                    page_template = 'vn/subscribes/thankyou.html'
                    return render(request, page_template,
                                  {
                                      "amt": amount, "currency": "VND",
                                      "facebook_pixel": ["325175681738700"],
                                      "data_layer_id": crm_id, "data_layer_amount": amount,
                                      "method": "momo"
                                  })
                except:
                    logger.exception('wait_for_auto_redeem on momo thankyou api')

            voucher_list = self.get_voucher_list(order_id)
            # voucher_list = self.list_from_dict(self.get_voucher_dict(crm_id), True, 'vi')
            name = 'quý khách hàng'
            customer_email = 'EMAIL'
            return render(request, page_template,
                          {
                              "voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                              "discount_code": discount_code, "is_auto_redeem": False,
                              "amt": amount, "currency": "VND",
                              "facebook_pixel": ["325175681738700"],
                              "data_layer_id": crm_id, "data_layer_amount": amount,
                              "method": "momo",
                          })
        else:
            return render(request, fail_template,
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
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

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
                return render(request, page_template,
                              {"error_message": "Your payment did not go through. Please try again"})
            if not discount_code:
                discount_code = 'TELVI'
            quantity = 1
            discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))

            crm_id = payment_portal.MomoTweak.get_user_info(order_id)
            logger.info(f'Payment success order_id: {order_id}')
            try:
                # voucher_created = self.check_voucher_created(order_id)
                voucher_list = self.get_voucher_list(order_id)
            except Exception as e:
                logger.exception(f"No voucher created for: {order_id}. Will create new one.")
                voucher_list = False

            if not voucher_list:
                logger.info('Payment %s by Momo success' % _type)
                voucher_list, page_template, is_auto_redeem = \
                    self.gen_voucher_for_new_case(order_id, crm_id, membership, quantity,
                                                  discount_percent, discount_code,
                                                  amount, vnd_amount, price_reducing_code, lead_source,
                                                  name, phone, customer_email, device=device,
                                                  _type=_type, country=country, data_post=data_post)
                name = 'quý khách hàng'
                customer_email = 'EMAIL'
                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code, "is_auto_redeem": False,
                               "data_layer_id": crm_id, "data_layer_amount": vnd_amount})
            else:
                # voucher_list = self.get_voucher_list(crm_id)
                # voucher_list = self.list_from_dict(self.get_voucher_dict(crm_id), True, 'vi')
                name = 'quý khách hàng'
                customer_email = 'EMAIL'
                return render(request, page_template,
                              {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                               'discount_code': discount_code, "is_auto_redeem": False,
                               "data_layer_id": crm_id, "data_layer_amount": vnd_amount})
        else:
            logger.info(f'Payment by Momo unsuccess with errorCode {errorCode}')
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

    def gen_voucher_for_new_case(self, order_id, crm_id, membership, quantity, discount_percent, discount_code,
                                 amount, vnd_amount, price_reducing_code, lead_source,
                                 name, phone, customer_email, device="!iPhone",
                                 _type="LEAD", country="VN", data_post={}):
        if country == 'VN':
            page_template = 'pages/payment/new-vn.html'
        elif country == 'JP':
            page_template = 'pages/payment/new-jp.html'
        else:
            page_template = 'pages/payment/new-en.html'
        self.code_applied(price_reducing_code)

        voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, discount_code, amount,
                                             price_reducing_code=price_reducing_code,
                                             method='momo', lead_source='')
        # discount_code = f'{discount_code}MO' if discount_code != "" else 'TELVIMO'
        now = datetime.datetime.now()
        formatted_date = now.strftime("%Y-%m-%d")
        month = now.strftime("%m")
        _membership_amount = amount

        is_auto_redeem = False
        if discount_code == 'SUBSCRIPT':
            is_auto_redeem = self.auto_redeem(crm_id, voucher_dict, order_id, membership)
            if is_auto_redeem:
                page_template = 'vn/subscribes/thankyou.html'

        if not is_auto_redeem:
            self.send_email(name, customer_email, self.list_from_dict(voucher_dict, True, 'vi'), discount_code,
                            country, **self.bonus(price_reducing_code, membership=membership))
            for _membership, voucher_list in voucher_dict.items():
                fpt.send_to_fpt(name, customer_email, voucher_list, phone, str(_membership), 'MOMO')

        if len(list(voucher_dict.keys())) > 1:
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
        else:
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
            # voucher_list = self.list_from_dict(voucher_dict)
        self.post_to_dynamodb(order_id, discount_percent, voucher_list, customer_email, str(discount_code),
                              str(membership))
        package_dict = self.get_package_dict(membership, discount_code, 'vnd', price_reducing_code, voucher_dict)
        self.post_to_rev_tracking_vietnam(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                                  str(membership), _membership_amount, device, phone, 'MOMO',
                                  formatted_date=formatted_date, month=month,
                                  price_reducing_code=price_reducing_code, package_dict=package_dict,
                                  lead_source=lead_source, order_id=order_id)
        self.post_to_gsheet_vietnam(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                            str(membership), _membership_amount, device, phone, 'MOMO',
                            formatted_date=formatted_date, month=month,
                            price_reducing_code=price_reducing_code, package_dict=package_dict,
                            lead_source=lead_source, order_id=order_id)
        self.save_payment(crm_id, lead_source, 'momo',
                          user_info={'name': name, 'email': customer_email, 'phone': phone,
                                     'type': _type, 'country': 'VN'},
                          payment_info={'data': data_post},
                          discount_info={'voucher': voucher_list, 'membership': membership,
                                         'amount': amount, 'currency': 'USD',
                                         'discount_code': discount_code,
                                         'price_reducing_code': price_reducing_code,
                                         'vnd': vnd_amount},
                          campaign_info={})
        if _type == 'DEAL':
            zoho.update_payment_deal_on_zoho(crm_id, voucher_list, 'MOMO')
        else:
            zoho.convert_lead_to_deal(crm_id, 'MoMo', vnd_amount, name, voucher_list)
        return voucher_list, page_template, is_auto_redeem

    def post(self, request):
        logger.info(f'MomoReturn Post :: {dict(request.POST.dict())}')
        try:
            return self.process(request, request.POST.dict())
        except:
            logger.exception(f'MomoReturn Post :: {dict(request.POST.dict())}')


class ShopeeNotify(BasePaymentViewVN):
    _tweak = ShopeeTweak
    _method = settings.SHOPEE_METHOD
    _country_code = 'VN'
    _default_currency = 'VND'

    def get(self, request):
        """
        Wait for voucher being created and show customer
        return_url?amount=1000&client_id=11000193&reference_id=Test_returnURL_015&result_code=204 &signature=LZJKgra6apb8-wNJE7pDEVNbiVfq5uzhfk41YJJLr1E%3D
        """
        # country = get_ip(request)
        country = self._country_code
        page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)
        result_code = request.GET.get('result_code', '')
        amount = int(float(request.GET.get('amount', 0)))/100
        order_id = request.GET.get('reference_id', '')
        transaction_sn = request.GET.get('transaction_sn', '')
        client_id = request.GET.get('client_id', '')
        signature = request.GET.get('signature', '')
        if result_code == 201:
            return render(request, fail_template,
                          {"error_message": "Thanh toán đã bị huỷ, vui lòng thực hiện lại."})
        elif result_code == 202:
            return render(request, fail_template,
                          {"error_message": "Thanh toán không thành công, vui lòng thực hiện lại."})
        elif result_code == 204:
            return render(request, fail_template,
                          {"error_message": "Hết hạn thanh toán, vui lòng thực hiện lại."})

        key = settings.SHOPEE_SECRET_KEY_WEB if client_id == settings.SHOPEE_CLIENT_ID_WEB \
            else settings.SHOPEE_SECRET_KEY_APP
        data = request.META['QUERY_STRING'].split('&signature')
        data_rest = data[-1].split('&', 1)
        if len(data_rest) > 1:
            data = f'{data[0]}&{data_rest[-1]}'
        else:
            data = data[0]
        check_signature = generate_redirect_shopee_signature(data, key)
        if signature != check_signature:
            return render(request, fail_template,
                          {"error_message": "Thanh toán không thể xác thực, vui lòng thực hiện lại."})

        try:
            self.wait_for_voucher(order_id)
        except:
            logger.exception('wait_for_voucher on momo thankyou api')
            return render(request, fail_template,
                          {"error_message": "Sorry, system timeout. Please contact us if you need support!"})
        crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source = \
            self._tweak.get_user_info(order_id)
        if discount_code == 'SUBSCRIPT':
            # wait for subsciption and show result if success, return voucher (manual redeem) if false
            try:
                self.wait_for_auto_redeem(order_id)
                page_template = 'vn/subscribes/thankyou.html'
                return render(request, page_template,
                              {
                                  "amt": amount, "currency": "VND",
                                  "facebook_pixel": ["325175681738700"],
                                  "data_layer_id": crm_id, "data_layer_amount": amount,
                                  "method": self._method
                              })
            except:
                logger.exception('wait_for_auto_redeem on momo thankyou api')

        voucher_list = self.get_voucher_list(order_id)
        # voucher_list = self.list_from_dict(self.get_voucher_dict(crm_id), True, 'vi')
        name = 'quý khách hàng'
        customer_email = 'EMAIL'
        return render(request, page_template,
                      {
                          "voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                          "discount_code": discount_code, "is_auto_redeem": False,
                          "amt": amount, "currency": "VND",
                          "facebook_pixel": ["325175681738700"],
                          "data_layer_id": crm_id, "data_layer_amount": amount,
                          "method": self._method,
                      })

    def process(self, request, data):
        data_post = json.loads(data)
        logger.info(f'Header {request.META} {data_post}')
        device = get_device(request)
        logger.debug("device: ", device)

        # country = get_ip(request)
        ip = request.META.get("HTTP_CF_CONNECTING_IP")
        if settings.ELSA_STAGE == 'production' and ip not in settings.SHOPEE_IPS:
            logger.warning(f'Shopee Post :: IP not in range')
            return HttpResponse(json.dumps({
                "errcode": 1,
                "debug_msg": 'IP not in range',
            }), content_type='application/json')
        order_no = data_post.get('reference_id')
        client_id = request.META.get("HTTP_X_AIRPAY_CLIENTID")
        signature = request.META.get("HTTP_X_AIRPAY_REQ_H")
        key = settings.SHOPEE_SECRET_KEY_WEB if client_id == settings.SHOPEE_CLIENT_ID_WEB \
            else settings.SHOPEE_SECRET_KEY_APP

        check_signature = generate_shopee_signature_check(data, key)

        if signature != check_signature:
            logger.warning(
                f'Shopee Post :: signature {signature} != check_signature {check_signature}')
            return HttpResponse(json.dumps({
                "errcode": 2,
                "debug_msg": 'Signature not match',
            }), content_type='application/json')


        try:
            # voucher_created = self.check_voucher_created(order_no)
            voucher_list = self.get_voucher_list(order_no)
        except Exception as e:
            logger.exception(f"No voucher created for: {order_no}. Will create new one.")
            voucher_list = False
        if not voucher_list:
            quantity = 1
            device = ''
            method = self._method
            currency = self._default_currency
            vnd_amount = int(data_post.get('amount')) / 100
            # amount = self.convert_to_usd(vnd_amount, 'vnd')
            crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source = \
                self._tweak.get_user_info(order_no)
            if not discount_code:
                discount_code = 'TELVI'
            customer_email = payer_email
            customer_name = name
            payment_info = data_post
            voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                                customer_email, phone,
                                                lead_source, discount_code, price_reducing_code, membership,
                                                quantity,
                                                vnd_amount, currency.lower(),
                                                device, method, payment_info)

            return HttpResponse(json.dumps({
                "errcode": 0,
                "debug_msg": 'success',
            }), content_type='application/json')
        else:
            return HttpResponse(json.dumps({
                "errcode": 0,
                "debug_msg": 'success',
            }), content_type='application/json')

    def post(self, request):
        try:
            return self.process(request, request.body)
        except:
            logger.exception(f'Shoppe Post :: {dict(request.POST.dict())} {request.body}')


class PaymentFix(BasePaymentViewVN):
    def simple_process(self, request, count_discount_code_applied, price_reducing_code, membership, discount_percent,
                       total_amount, vnd_amount,
                       customer_name, customer_email, phone, _type, order_id, crm_id, method='MOMO', lead_source=''):
        discount_code = 'TELVI'

        if count_discount_code_applied:
            self.code_applied(price_reducing_code)
        try:
            voucher_list = self.get_voucher_list(order_id)
        except:
            voucher_list = False
        if method == "MOMO":
            voucher_list, page_template, is_auto_redeem = \
            MomoReturn().gen_voucher_for_new_case(order_id, crm_id, membership, 1,
                                          discount_percent, discount_code,
                                          total_amount, vnd_amount, price_reducing_code, lead_source,
                                          customer_name, phone, customer_email,
                                          _type=_type)
        else:
            PayooNotify().gen_voucher_for_new_case(order_id, crm_id, membership, 1,
                                                   discount_percent, discount_code,
                                     total_amount, vnd_amount, price_reducing_code, lead_source,
                                     customer_name, phone, customer_email,
                                     _type=_type)
        name = 'quý khách hàng'
        customer_email = 'EMAIL'
        return render(request, self.get_template('VN'),
                      {"voucher_list": voucher_list, "customer_email": customer_email, 'name': customer_name,
                       'discount_code': discount_code})

    def base_zoho(self, request, order_id, crm_id, method='MOMO', lead_source=''):  # TODO get lead_source from CRM
        _type = request.GET.get('lead_or_deal', 'LEAD')
        discount_code = request.GET.get('discount_code', 'TELVI')
        # TODO: discount_code can get from zoho
        count_discount_code_applied = True
        flag = 1
        if _type == 'LEAD':
            lead_info = zoho.get_lead_by_lead_id(crm_id)
            if lead_info:
                json_data = json.loads(lead_info)["data"][0]
                email = json_data.get('Email')
                if not email:
                    flag = 0
                membership = zoho.get_membership(json_data)
                lead_status = json_data['Lead_Status']
                assert f"Already Paid - {method}".lower() == lead_status.lower()
                if not membership:
                    membership = 'lifetime_membership'
                name = json_data['Full_Name']
                phone = json_data['Phone']
                price_reducing_code = request.GET.get('price_reducing_code', '')
                if not price_reducing_code:
                    price_reducing_code = json_data.get('Discount_Code', '') \
                        if json_data.get('Discount_Code') not in ('null', 'None', None) else ''
            else:
                flag = 0
        else:
            deal_info = zoho.get_deal_from_deal_zoho(crm_id)
            if deal_info:
                if 'Code' in deal_info:
                    if deal_info['Code'] is not None and deal_info['Code'] not in ('None', 'null'):
                        return HttpResponse("This deal already had a voucher, please check CRM")
                email = deal_info.get('Email')
                if not email:
                    customer_info = zoho.get_info_from_contact_zoho(deal_info['Contact_Name']['id'])
                    email = customer_info.get('Email')
                name = deal_info['Deal_Name']
                phone = deal_info['Phone_number']
                price_reducing_code = request.GET.get('price_reducing_code', '')
                if not price_reducing_code:
                    price_reducing_code = deal_info.get('Discount_Code', '') if deal_info.get('Discount_Code') != 'null' else ''

                # membership = zoho.package_sold_to_membership(deal_info['Package_sold'])
                membership = zoho.get_membership(deal_info)
            else:
                flag = 0
        if not flag:
            return
        data = {
            'id': '',
            'customer_name': name,
            'customer_email': email,
            'phone': phone,
            'membership': membership,
            'type': _type,
            'price_reducing_code': price_reducing_code
        }
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        phone = data.get('phone')
        membership = data.get('membership')
        _type = data.get('type', _type)
        currency = 'vnd'
        price_reducing_code = data.get('price_reducing_code', '')

        order_description, amount_order = self.get_amount(membership, discount_code=discount_code, currency=currency)
        vnd_amount = amount_order
        total_amount = self.convert_to_usd(amount_order, currency='vnd')
        discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))

        return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
                                   discount_percent,
                                   total_amount, vnd_amount, customer_name, customer_email, phone, _type,
                                   order_id, crm_id,
                                   method=method, lead_source=lead_source)


class MomoFix(PaymentFix):
    def get(self, request):
        API_KEY = request.GET.get('api_key')
        if API_KEY == settings.API_KEY:
            order_id = request.GET.get('order_id', '')
            crm_id = payment_portal.MomoTweak.get_user_info(order_id)
            request_id = request.GET.get('request_id', '')
            if request_id:
                return self.base_momo_request_id(request, order_id, crm_id)
            return self.base_zoho(request, order_id, crm_id, method='MOMO')

    def manual(self, request):
        data = request.GET
        _type = 'LEAD'
        count_discount_code_applied = True
        order_id = data.get('order_id')
        crm_id = payment_portal.MomoTweak.get_user_info(order_id)
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        phone = data.get('phone')
        membership = data.get('membership')
        _type = data.get('type', _type)
        discount_code = data.get('discount_code', 'TELVI')
        currency = 'vnd'
        lead_source = data.get('lead_source', 'unknown')
        if data.get('requestId'):
            requestId = data.get('requestId')
            _ = payment_portal.MomoTweak.break_info(requestId)
            try:
                membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
                lead_source = _[7]
            except ValueError:
                logger.warning(f'Old payoo payment {_}')
                return render(request, self.get_fail_template('VN'),
                              {"error_message": "Your payment did not go through. Please try again"})
        order_description, amount_order = self.get_amount(membership, discount_code=discount_code, currency=currency)
        vnd_amount = amount_order
        total_amount = self.convert_to_usd(amount_order, currency='vnd')
        discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))
        price_reducing_code = ''

        return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
                                   discount_percent,
                                   total_amount, vnd_amount, customer_name, customer_email, phone, _type,
                                   order_id, crm_id,
                                   lead_source=lead_source,
                                   )

    def base_log(self, request):
        data_post = request.GET.dict()
        return MomoReturn().process(request, data_post)

    def base_momo_request_id(self, request, order_id, crm_id):
        count_discount_code_applied = True
        currency = 'vnd'
        data = request.GET.dict()
        if data.get('request_id'):
            requestId = data.get('requestId')
            _ = payment_portal.MomoTweak.break_info(requestId)
            try:
                membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
                lead_source = _[7]
            except ValueError:
                logger.warning(f'Old payoo payment {_}')
                return render(request, self.get_fail_template('VN'),
                              {"error_message": "Your payment did not go through. Please try again"})
            customer_name = customer_email
            order_description, amount_order = self.get_amount(membership, discount_code=discount_code, currency=currency)
            # TODO: recalculate real price if price_reducing_code is not null
            vnd_amount = amount_order
            total_amount = self.convert_to_usd(amount_order, currency='vnd')
            discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))

            return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
                                       discount_percent,
                                       total_amount, vnd_amount, customer_name, customer_email, phone, _type,
                                       order_id, crm_id,
                                       lead_source=lead_source)


class PayooFix(PaymentFix):

    def manual(self, request):
        _type = 'DEAL'
        count_discount_code_applied = True
        data = request.GET
        order_id = data.get('order_id')
        crm_id, session = payment_portal.PayooTweak.get_user_info(order_id)
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        phone = data.get('phone')
        membership = data.get('membership')
        _type = data.get('type', _type)
        discount_code = data.get('discount_code', 'TELVI')
        currency = 'vnd'
        if session:
            _ = payment_portal.PayooTweak.break_info(session)
            try:
                membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
                lead_source = _[7]
            except (ValueError, IndexError):
                logger.info(f'Old payoo payment {_}')
                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
        order_description, amount_order = self.get_amount(membership, discount_code=discount_code, currency=currency)
        vnd_amount = amount_order
        total_amount = self.convert_to_usd(amount_order, currency='vnd')
        discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))
        price_reducing_code = ''
        return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
                                   discount_percent,
                                   total_amount, vnd_amount, customer_name, customer_email, phone, _type,
                                   order_id, crm_id,
                                   lead_source=lead_source)

    def base_log(self, request):
        # data_post = {}
        # data_post = request.GET.dict()
        request.POST = request.GET
        return PayooNotify().post(request)

    def base_payoo_order_id(self, request):
        currency = 'vnd'
        count_discount_code_applied = True
        data = request.GET.dict()
        order_id = data.get('order_id')
        crm_id, session = payment_portal.PayooTweak.get_user_info(order_id)
        if session:
            try:
                _ = payment_portal.PayooTweak.break_info(session)
                try:
                    membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
                    lead_source = _[7]
                except (ValueError, IndexError):
                    logger.info(f'Old payoo payment {_}')
                    return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
                customer_name = name
                tx = crm_id
                order_description, amount_order = self.get_amount(membership, discount_code=discount_code, currency=currency)
                vnd_amount = amount_order
                total_amount = self.convert_to_usd(amount_order, currency='vnd')
                discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))

                return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
                                           discount_percent,
                                           total_amount, vnd_amount, customer_name, customer_email, phone, _type,
                                           order_id, crm_id,
                                           method='PAYOO', lead_source=lead_source)
            except:
                pass

        return self.base_zoho(request, order_id, crm_id, method='PAYOO')

    def get(self, request):
        API_KEY = request.GET.get('api_key')
        if API_KEY == settings.API_KEY:
            return self.base_payoo_order_id(request)


@log_api_method
class StripeNotify(BasePaymentView):
    _tweak = StripeOnetimeTweak
    _method = settings.STRIPE_METHOD

    def get_name(self, customer_country):
        if customer_country == 'VN':
            return 'quý khách hàng'
        elif customer_country == 'JP':
            return ''
        elif customer_country == 'TH':
            return ''
        else:
            return 'Sir/Madam'

    def check_vouchers(self, order_no):
        is_redeemed = False
        voucher_list = []
        voucher_created = False
        auto_redeem_failed = False
        crm_id = order_no.replace(self._method, '')
        discount_info = {}
        lead_source = ''
        try:
            if crm_id != '':
                data = SuccessPayment.get(crm_id=crm_id)
                if data is not None:
                    is_redeemed = True
                    voucher_created = True
                    discount_info = data.discount_info
                    voucher_list = discount_info.get('voucher')
                    lead_source = data.lead_source
        except Exception as e:
            logger.exception(f'StripeNotify check_vouchers {str(e)}')
            pass

        return voucher_created, voucher_list, is_redeemed, auto_redeem_failed, discount_info, lead_source

    def get(self, request):
        page_template = 'pages/payment/thank-you-stripe.html'
        p_id = request.GET.get('id', '')
        is_check_voucher = request.GET.get('is_check_voucher', '0')
        order_no = request.GET.get('order_id', '')
        is_trial = False  # one-time
        is_redeemed = False
        voucher_list = []
        voucher_created = False
        auto_redeem_failed = False

        voucher_created, voucher_list, is_redeemed, auto_redeem_failed, discount_info, lead_source = self.check_vouchers(order_no)

        # ajax call
        if is_check_voucher == '1':
            return HttpResponse(json.dumps({
                "voucher_created": voucher_created,
                "voucher_list": voucher_list,
                "auto_redeem_failed": auto_redeem_failed,
                "is_redeemed": is_redeemed,
                "lead_source": lead_source,
                "order_id": order_no,
            }), content_type='application/json')

        return render(request, page_template, {
            "is_onetime": True,
            "voucher_created": voucher_created,
            "voucher_list": voucher_list,
            "auto_redeem_failed": auto_redeem_failed,
            "is_redeemed": is_redeemed,
            'environ': settings.ENVIRON,
            "method": "stripe",
            "is_trial": is_trial,
            "amt": request.GET.get('amount', 0),
            "currency": request.GET.get('currency', '').upper(),
            "discount_info": discount_info,
            "lead_source": lead_source,
            "order_id": order_no,
        })

    def post(self, request):
        body = json.loads(request.body.decode('utf-8'))
        logger.info(f'[StripeNotify] {body}')

        event = body.get('event', '')
        if event == 'Succeeded':
            data = body.get('data', {})
            order_no = data.get('order_id', '')

            try:
                payment_info = self._tweak.get_user_info(order_no)
                if payment_info:
                    membership, phone, c_email, discount_code, price_reducing_code, data_type, name, amount, currency, lead_source, crm_id, device = payment_info
                    quantity = 1
                    # get amount / currency from webhook
                    amount = float(data.get('revenue') or data.get('amount'))
                    currency = data.get('currency')
                    discount_percent = self.get_discount_percent(discount_code, currency, amount, str(membership))
                    usd_amount = self.convert_to_usd(amount, currency)
                    voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, discount_code, usd_amount,
                                                         price_reducing_code=price_reducing_code,
                                                         method=self._method, lead_source=lead_source)
                    voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
                    formatted_date = datetime.datetime.now().strftime("%Y-%m-%d")

                    multi_membership = MultiMembership()
                    package_dict = multi_membership.get_package_dict(membership=membership,
                                                                     discount_code=discount_code,
                                                                     currency=currency,
                                                                     price_reducing_code=price_reducing_code,
                                                                     voucher_dict={
                                                                         membership: voucher_list
                                                                     })
                    self.post_to_rev_tracking_global(order_no, discount_percent, voucher_list, c_email, discount_code,
                                              membership, usd_amount, formatted_date=formatted_date, device=device,
                                              method=self._method, package_dict=package_dict, lead_source=lead_source)
                    self.post_to_gsheet_global(order_no, discount_percent, voucher_list, c_email, discount_code,
                                        membership, usd_amount, formatted_date=formatted_date, device=device,
                                        method=self._method, package_dict=package_dict, lead_source=lead_source)
                    self.save_payment(crm_id=crm_id, lead_source=lead_source, method=self._method,
                                      user_info={'email': c_email},
                                      payment_info={'data': payment_info},
                                      discount_info={'voucher': voucher_list, 'membership': membership,
                                                     'amount': usd_amount, 'currency': 'USD',
                                                     'payment_amount': amount, 'payment_currency': currency,
                                                     'discount_code': discount_code, 'price_reducing_code': price_reducing_code},
                                      campaign_info={})
                    if len(list(voucher_dict.keys())) > 0:
                        if name == '':
                            name = self.get_name('')
                        self.send_email(name, c_email, voucher_list, discount_code, '', method=self._method)

                    subject = 'Lifetime ELSA Pro Purchase Confirmation'
                    template = 'onetime-stripe-en'
                    self.send_email_sub_stripe(name, c_email, template, subject)
            except Exception as e:
                email.send_mail_async(settings.ADMIN_MAILS, 'Stripe Notify Error', f'Error: {e}')
                logger.exception(f'StripeNotify {str(e)}')
                pass

        return HttpResponse(json.dumps(body), content_type='application/json')


class StripeCheckout(BaseLandingView):
    def get(self, request):
        page_template = 'pages/payment/stripe/checkout.html'
        return render(request, page_template,{
                'environ': settings.ENVIRON,
                'prices': self.get_prices(request),  # base on self.prefix
            })


class AjaxCheckLeadByOrder(BasePaymentView):
    def get(self, request):
        order_id = request.GET.get('order_id', '')
        lead_source = ''
        try:
            data = SuccessPayment.get(crm_id=order_id)
            if data is not None:
                lead_source = data.lead_source
        except Exception as e:
            logger.exception(f'Get StripeNotify {str(e)}')
            pass
        return HttpResponse(json.dumps({'lead_source': lead_source}), content_type='application/json')

# /new-payment/thank-you/momo?
# partnerCode=MOMOHTVH20190312&
# accessKey=FJt0NkSoJ7MMCibQ&
# requestId=bGlmZXRpbWVfbWVtYmVyc2hpcF9fMDc5MzMyNzE3MV9fYmlnYm95OTAxOTAyQGdtYWlsLmNvbV9fQVBSTFRfX0NPVklENTBfX0xFQURfX1bFqSBQaOG6oW0gQW5oIMSQ4bupY19fTFAyNA==&
# amount=1645000&
# orderId=3360854000149097920_momo_765a8fca&
# orderInfo=1%20x%20Kh%C3%B3a%20h%E1%BB%8Dc%20n%C3%B3i%20ti%E1%BA%BFng%20Anh%20ELSA%20kh%C3%B4ng%20gi%E1%BB%9Bi%20h%E1%BA%A1n&
# orderType=momo_wallet&
# transId=16491111497&
# message=Success&
# localMessage=Th%C3%A0nh%20c%C3%B4ng&
# responseTime=2021-09-12%2009:45:30&
# errorCode=0&
# payType=qr&
# extraData=V%C5%A9%20Ph%E1%BA%A1m%20Anh%20%C4%90%E1%BB%A9c&
# signature=768bee9e7f0bdd4439063e37e8919a9dde0f50230aef9635a19494b130bd6487
