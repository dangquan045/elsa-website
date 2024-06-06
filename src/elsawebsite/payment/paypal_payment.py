import datetime
import logging
import math
import urllib
from urllib import parse

import requests
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render

from api.models import PaypalPending, PaypalPayment, Subscription, TrackingLeadSource, PaypalUnverified
from discount.models import DiscountCode
from elsawebsite.discount_plan import DiscountFirst, DiscountSecond, PACKAGES
from elsawebsite.payment.base import BaseVoucherPayment
from elsawebsite.utils import email, voucher_util
from elsawebsite.utils.currency_format import two_decimal_number
from elsawebsite.utils.payment_portal import PayPalTweak
from elsawebsite.utils.voucher_util import product_code_to_product_type
from helper import profile as pf
from zohoelsa.models import LeadsGlobal
from elsawebsite.exception import UnimplementedPrice
from elsawebsite.utils import fpt
from elsawebsite.utils import get_ip, get_device
from elsawebsite.utils import payment_portal
from elsawebsite.utils import zoho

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


class NewPayPal(BaseVoucherPayment):
    _tweak = PayPalTweak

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

    def verify_paypal_notification(self, data):
        try:
            url = settings.PAYPAL_URL

            body = {"cmd": "_notify-validate", **data}
            paypal_response = requests.post(url, body)

            _text = paypal_response.text
            _status = paypal_response.status_code
            if _status == 200 and _text == 'VERIFIED':
                return True

        except:
            logger.exception(f'check_paypal_data {data}')
        return False

    def get_paypal_data(self, tx):
        _text = ''
        _status = ''
        try:
            url = settings.PAYPAL_URL
            identity_token = settings.PAYPAL_IDENTITY_TOKEN

            body = {"cmd": "_notify-synch", "tx": tx, "at": identity_token}
            paypal_response = requests.post(url, body)

            _text = paypal_response.text
            _status = paypal_response.status_code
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
        except:
            logger.exception(f'get_paypal_data {tx}: {_status} {_text}')
            raise ValueError(f'get_paypal_data {tx}: {_status} {_text}')

    @pf.run_async_in_thread
    def saving_unverified_payment(self, tx, url, paypal_data):
        customer_email = paypal_data.get('payer_email').replace('%40', '@')
        PaypalUnverified.get_or_create(tx=tx, url=url, email=customer_email, data=paypal_data)

    @pf.run_async_in_thread
    def saving_pending_payment(self, tx, url, paypal_data):
        customer_email = paypal_data.get('payer_email', None)
        if customer_email is None:
            customer_email = paypal_data.get("payer", {}).get("email_address", "")
        if customer_email:
            email_address = customer_email.replace('%40', '@')
            PaypalPending.get_or_create(tx=tx, url=url, email=customer_email, data=paypal_data)

    def is_match(self, paypal_data, amt, order_no, membership, currency, signature, is_notify=False):
        """
        Check if request come from a real payment
        """
        if not is_notify:
            # in notification request, the verification data is retrieved from database so no need to check
            # In return url request, we check this before actually retrieving data from database so we have to check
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
        return render(
            request,
            page_template,
            {"error_message": "Your payment is under process, you will receive an email with a voucher code sent to "
                              "your PayPal email. Please keep an eye on the mailbox of your PayPal email address. "
                              "If you don’t receive an email in 30 minutes, please contact support@elsanow.io"}
        )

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
            # Check to reduce number of query to DBD
            logger.info(f'paypal_data {paypal_data}')
            logger.warning(f'Paypal fail case not matched: {request.GET.dict()}')
            return self.fail_case(request)
        if order_no:
            crm_id, session = payment_portal.PayPalTweak.get_user_info(order_no)
            try:
                _membership, phone, _, discount_code, price_reducing_code, _type, _, _amt, _currency, lead_source = \
                    payment_portal.PayPalTweak.break_info(session)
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
        customer_country = paypal_data.get('residence_country', '')
        # No need to check auto_redeem
        try:
            first_name = urllib.parse.unquote(first_name)
            last_name = urllib.parse.unquote(last_name)
        except Exception as e:
            logger.debug("unquote names failed: ", e)

        name = self.get_name(customer_country)  # (first_name + ' ' + last_name).replace('+', ' ')
        page_template = self.get_template(customer_country)

        # voucher_list = self.list_from_dict(self.get_voucher_dict(tx))
        voucher_list = voucher_util.get_voucher_list(tx)
        return render(request, page_template,
                      {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                       'discount_code': '', 'method': 'paypal', 'lead_source': '', 'transaction_id': tx,
                       'amt': amt, 'currency': currency.upper(), 'is_global': is_global})

    def success_case(self, request, tx, paypal_data, discount_code, price_reducing_code, crm_id, crm_type, phone,
                     lead_source, order_no=''):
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

        customer_name = (first_name + ' ' + last_name).replace('+', ' ')
        # send voucher
        page_template = self.get_template(customer_country)

        # usd_amount = self.convert_to_usd(amt, currency)
        # discount_percent = self.get_discount_percent(discount_code, currency, amt, membership)
        # prefix = discount_code
        payment_info = {'data': paypal_data}
        voucher_list = self.success_payment(tx, crm_id, crm_type, customer_name, customer_country,
                                            customer_email, phone,
                                            lead_source, discount_code, price_reducing_code, membership,
                                            quantity,
                                            float(amt), currency.lower(),
                                            device, PAYPAL_METHOD, payment_info,
                                            check_voucher_created=False,
                                            language=request.LANGUAGE_CODE)

        # auto redeem
        # Now paypal use for global payment of lifetime membership only.
        # User login/signup before purchasing -> auto redeem
        is_auto_redeem = self.auto_redeem(crm_id, self.voucher_dict, order_no, membership)
        if is_auto_redeem and customer_country == 'VN':
            page_template = 'vn/subscribes/thankyou.html'

        self.send_email(customer_name, customer_email, voucher_list, discount_code, customer_country,
                        is_auto_redeem=is_auto_redeem, product_types=self.get_product_types(self.package_dict))

        # Get utm_medium from LeadsGlobal
        data_lead_global = {}
        query_dict = {}
        if lead_source == 'AFF' or lead_source == 'AFFSHAREASALE':
            try:
                discount_price, list_price = DiscountFirst(discount_code, currency).get_price_info(amt, membership)
            except:
                discount_price, list_price = 0, 0
            self.update_lead_global(membership, crm_id, tx, paypal_data, discount_price,
                                    list_price, price_reducing_code, voucher_list)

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
                tracking_data = TrackingLeadSource.get_tracking_data(crm_id)
                logger.info(f'query_dict {tracking_data} {crm_id}')
                if tracking_data and tracking_data.get('query_dict'):
                    query_dict = tracking_data.get('query_dict')
            except Exception as e:
                logger.warning(f"get get_web_tracking_data {str(e)}")
                pass

        return render(request,
                      page_template,
                      {"voucher_list": voucher_list,
                       "customer_email": customer_email, 'name': customer_name, 'discount_code': discount_code,
                       'method': 'paypal',
                       'lead_source': lead_source, 'transaction_id': tx, 'amt': amt, 'currency': currency.upper(),
                       'data_lead_global': data_lead_global, 'query_dict': query_dict,
                       "is_auto_redeem": is_auto_redeem, 'is_global': is_global}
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

        try:
            response_status, paypal_data = self.get_paypal_data(tx)  # 2023/08/03 API changed -> can not get paypal data for later check ->
        except:
            response_status, paypal_data = '', request.GET.dict()
            # self.saving_unverified_payment(tx, request.META.get("RAW_URI", request.path), request.GET.dict())
            # return self.fail_case(request)

        status = request.GET.get('st')
        if status == 'Pending' or paypal_data.get('payment_status') == 'Pending':
            # if settings.ENVIRON == 'PROD':
            #     email.send_mail_async(settings.ADMIN_MAILS,
            #                           'Pending Payment',
            #                           f'Request: {request.META.get("RAW_URI")} \n \nData: {paypal_data}', bcc_to_admins=False)
            self.saving_pending_payment(tx, request.META.get("RAW_URI", request.path), paypal_data)
        if status != 'Completed' and paypal_data.get('payment_status') != 'Completed':
            return self.fail_case(request)
        # if not paypal_data or response_status != 'SUCCESS':
        #     # NOTE: paypal_data become unavailable after few days
        #     # TODO: inform user to contact support
        #     logger.warning(f'/paypal1 empty data with tx {tx}')
        #     return self.fail_case(request)

        # if paypal_data.get('receiver_id') != settings.MERCHANT_ID:
        #     email.send_mail_async(settings.ADMIN_MAILS, 'paypal case need to check receiver_id',
        #                           f'{paypal_data} {request.GET.dict()}', bcc_to_admins=False)
        #     return self.fail_case(request)

        logger.info(f'/paypal1 tx: {tx} data: {paypal_data}')
        if not response_status:
            # do not have full paypal_data to run new _api so wait for post IPN
            try:
                voucher_util.wait_for_voucher(tx)
            except:
                logger.exception('wait_for_voucher paypal')
                return self.fail_case(request)

        try:
            voucher_created = voucher_util.check_voucher_created(tx)
            if voucher_created:
                # TODO: inform user to check their email instead of render result
                logger.warning(f'Rerun paypal {request.GET.dict()}')
                if not paypal_data:
                    paypal_data = request.GET.dict()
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
                                  f'{paypal_data} {request.GET.dict()}', bcc_to_admins=False)

        # OLD paypal method
        logger.warning(f'OLD paypal method {request.GET.dict()}')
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
        # usd_amount = self.convert_to_usd(amt, currency)
        ratio, usd_amount = self.ratio_convert_to_usd(amt, currency)

        discount_percent = self.old_get_discount_percent(membership, usd_amount)
        # group discount (family appspecial-cd4, stopped)
        if discount_code == 'APPVI03' and amt == 128.12:
            quantity = 5
            membership = "one_year_credit"
            usd_amount = round(usd_amount / 5, 2)

        # NOTE: below function already check for promotion like buy 1 get 1, look at it if you want
        # to implement something like that
        voucher_dict = voucher_util.gen_voucher_list(membership, quantity, discount_percent, discount_code, usd_amount)
        _membership_amount = usd_amount
        if len(list(voucher_dict.keys())) > 1:
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
        else:
            voucher_list = self.list_from_dict(voucher_dict)

        # self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, discount_code, membership)
        formatted_date = datetime.datetime.now().strftime("%Y-%m-%d")
        # package_dict = self.get_package_dict(membership, discount_code, currency, '', voucher_dict)
        package_dict = {
            membership: {
                'quantity': quantity,
                'amount': amt,
                'currency': currency,
                'vouchers': voucher_list,
                'usd': usd_amount,
                'usd_ratio': ratio,
                'product_type': product_code_to_product_type(membership, None)
            }
        }
        voucher_util.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, discount_code,
                                      membership, package_dict=package_dict)
        language = request.LANGUAGE_CODE
        self.post_to_rev_tracking_global(tx, discount_percent, voucher_list, customer_email, discount_code,
                                  membership, _membership_amount, formatted_date=formatted_date, device=device,
                                  package_dict=package_dict, country=customer_country, language=language)
        self.post_to_gsheet_global(tx, discount_percent, voucher_list, customer_email, discount_code,
                            membership, _membership_amount, formatted_date=formatted_date, device=device,
                            package_dict=package_dict, country=customer_country, language=language)
        self.send_email(name, customer_email, voucher_list, discount_code, customer_country,
                        product_types=self.get_product_types(package_dict))
        self.save_payment(f'HOSTED_PAYPAL_BUTTON_{tx}', '', 'hosted_paypal_button',
                          user_info={'name': name, 'email': customer_email, 'country': customer_country,
                                     'language': language},
                          payment_info={'data': paypal_data},
                          discount_info={'voucher': voucher_list, 'membership': membership, 
                                         'amount': amt,
                                         'currency': currency,
                                         'usd': usd_amount,
                                         'usd_ratio': ratio,
                                         'discount_code': discount_code},
                          campaign_info={},
                          package_dict=package_dict)
        # name = self.get_name(customer_country)
        # customer_email = 'EMAIL'
        return render(request, page_template,
                      {"voucher_list": voucher_list,
                       "customer_email": customer_email, 'name': name, 'discount_code': discount_code,
                       'method': 'paypal', 'is_global': is_global})


@log_api_method
class PaypalNotify(NewPayPal):
    def check_post_data(self, data):
        fields = ['txn_id', 'payment_status', 'receiver_id', 'mc_gross', 'payer_email', 'item_number', 'custom']
        for field in fields:
            if field not in data:
                return False
        return True

    def post(self, request):
        # https://developer.paypal.com/api/nvp-soap/ipn/IPNImplementation/
        # if not return 200 -> paypal call it again
        data = request.POST.dict()
        tx = data.get('txn_id')
        # if self.check_post_data(data):
        try:
            # Verify it is from paypal (can not rely on signature since it is showed on client)
            # https://developer.paypal.com/api/nvp-soap/ipn/IPNIntro/#id08CKFJ00JYK:
            # Before you can trust the contents of the message, you must first verify that the message came from PayPal.
            # To verify the message, you must send back the contents in the exact order they were received and precede
            # it with the command _notify-validate
            # response_status, paypal_data = self.get_paypal_data(tx) # this function no-longer work
            if not self.verify_paypal_notification(data):
                return HttpResponse('verify paypal data fail!')
        except:
            # self.saving_unverified_payment(tx, request.META.get("RAW_URI", request.path), data)
            # return HttpResponse('[accepted]')
            raise  # so payal call this hook again, no need to saving_unverified_payment

        paypal_data = data
        issue = None
        if paypal_data.get('case_type'):
            email.send_mail_async([*settings.ADMIN_MAILS, "cs@elsanow.io"], f"Paypal case {paypal_data.get('case_type')}",
                                  f'{paypal_data}', bcc_to_admins=False)
        if paypal_data.get('payment_status') == 'Pending':
            self.saving_pending_payment(tx, request.META.get("RAW_URI", request.path), paypal_data)
            issue = 'pending'
        if paypal_data.get('payment_status') != 'Completed':
            return HttpResponse(f"payment_status invalid: {paypal_data.get('payment_status')}")

        # if not paypal_data or response_status != 'SUCCESS':
        #     return HttpResponse('[accepted]')

        if paypal_data.get('receiver_id') != settings.MERCHANT_ID:
            logger.warning(f'paypal case need to check receiver_id: {paypal_data}')
            email.send_mail_async(settings.ADMIN_MAILS, 'paypal case need to check receiver_id',
                                  f'{paypal_data} {request.POST.dict()}', bcc_to_admins=False)
            return HttpResponse(f"receiver_id invalid: {paypal_data.get('receiver_id')}")

        agent = request.META.get('HTTP_USER_AGENT')
        if agent and agent != 'PayPal IPN ( https://www.paypal.com/ipn )':
            logger.warning(f'paypal case need to check agent: {agent} {data}')
            email.send_mail_async(settings.ADMIN_MAILS, 'paypal case need to check agent',
                                  f' {agent} {data}', bcc_to_admins=False)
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
                # Get  order data from database
                crm_id, session = payment_portal.PayPalTweak.get_user_info(order_no)
                try:
                    _membership, phone, _email, discount_code, price_reducing_code, _type, _name, _amt, _currency, lead_source = \
                        payment_portal.PayPalTweak.break_info(session)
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
                    if not self.is_match(paypal_data, _amt, order_no, _membership, _currency, signature, is_notify=True):
                        logger.warning(f'Paypal fail case not matched: {paypal_data}')
                        email.send_mail_async(settings.ADMIN_MAILS, 'paypal case need to check matching',
                                              f'{paypal_data}', bcc_to_admins=False)
                        issue = 'matching'

                except:
                    raise ValueError(f'bad session {session}')
            else:
                issue = 'order_no'
        else:
            issue = 'item_number'

        obj, created = PaypalPayment.get_or_create(transaction_id=tx, issue=issue,
                                    email=payer_email, item_number=item_number,
                                    order_no=order_no, crm_id=crm_id, session=session,
                                    session_breakdown=session_breakdown,
                                    data=paypal_data)
        if issue is None:
            # TODO: Handle payment
            obj.handled = True
            obj.save()
            amt = float(paypal_data['mc_gross'])
            item_number = paypal_data.get('item_number')
            currency = paypal_data['mc_currency'].lower()
            first_name = paypal_data['first_name']
            last_name = paypal_data['last_name']
            customer_name = (first_name + ' ' + last_name).replace('+', ' ')
            customer_email = paypal_data['payer_email'].replace('%40', '@')
            customer_country = paypal_data['residence_country']
            quantity = paypal_data.get('quantity', 1)
            device = ''
            # ------------------------------------------------------------------------------------
            order_no = item_number.split('-ELSASPEAK-')[-1]
            if order_no:
                crm_id = payment_portal.PayPalTweak.get_crm_id(order_no)
                all_data = self._tweak.get_all_data(order_no)
                payment_info, extra = all_data['order_info'], all_data['extra']
                extra = extra if extra is not None else {}
                language = extra.get('language', 'en')
                try:
                    _membership, phone, _email, discount_code, price_reducing_code, _type, name, _amt, _currency, lead_source = payment_info
                    amt = float(amt)
                except:
                    raise
                discount_code = discount_code.split(',')[0]
                membership = str(paypal_data.get('item_name', paypal_data.get('item_name1', '')))
                if price_reducing_code:
                    discount_second = DiscountSecond(price_reducing_code)
                    if not discount_second.check_price(amt, discount_code, currency, membership):
                        obj.issue = 'incorrect second discount'
                        obj.save()
                        return HttpResponse('[done]')
                else:
                    if _membership != membership or float(_amt) != float(amt) or _currency != currency:
                        print(f"compare::: {_membership}: {membership}, {_amt}: {amt}, {_currency}: {currency}")
                        if not self.check_price(discount_code, currency, amt, membership):
                            obj.issue = 'incorrect first discount'
                            obj.save()
                            return HttpResponse('[done]')

                payment_info = {
                    'data': paypal_data
                }

                # ------------------------------------------------------------------------------------
                voucher_list = self.success_payment(tx, crm_id, _type, customer_name, customer_country, customer_email, phone,
                                                    lead_source, discount_code, price_reducing_code, membership, quantity,
                                                    amt, currency,
                                                    device, settings.PAYPAL_METHOD, payment_info, language=language)

                obj.voucher = ','.join(voucher_list)
                try:
                    obj.save()
                except:
                    logger.exception('save paypal voucher')

                is_auto_redeem = self.auto_redeem(crm_id, self.voucher_dict, order_no, membership)
                self.send_email(customer_name, customer_email, voucher_list, discount_code, customer_country,
                                is_auto_redeem=is_auto_redeem, product_types=self.get_product_types(self.package_dict))
        return HttpResponse('[accepted]')
