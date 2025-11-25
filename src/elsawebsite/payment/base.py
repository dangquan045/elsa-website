import datetime
import logging
import re
import time
from urllib import parse

from django.conf import settings
from django.contrib.admin.utils import flatten
from django.http import HttpResponse
from django.template.loader import get_template
from django.utils import timezone
from django.views import View

from discount.models import DiscountCode
from elsawebsite.account_views import handle_redeem
from elsawebsite.discount_plan import DiscountFirst, BUY1GET1, ORDER_DESCRIPTION, PACKAGES, DiscountSecond
from elsawebsite.exception import PostToGoogleSheetError
from elsawebsite.utils.dsm_client import send_data_to_dsm_server
from elsawebsite.utils.s3 import Converter
from elsawebsite.utils.voucher_util import product_code_to_product_type
from helper import profile as pf

from api.models import SuccessPayment, TrackingLeadSource, Referral, ReferralPayment, Subscription
from elsawebsite.utils import gsheet, voucher_util, payment_portal
from elsawebsite.utils import email as email_sender

logger = logging.getLogger(__name__)


def membership_validator(view, req):
    def _membership_validate():
        membership = None
        if req.method == 'GET':
            membership = req.GET.get('membership')
        elif req.method == 'POST':
            membership = req.POST.get('membership')
        if membership is not None:
            if membership not in PACKAGES:
                logger.warning(f'400 wrong membership! {membership}')
                return False
            return True
        return False

    if not _membership_validate():
        return HttpResponse('wrong membership!', status=400)


validate_membership_decorator = pf.create_validation_decorator_for_class(membership_validator,
                                                                         HttpResponse('Invalidated', status=400))


class BasePayment(View, Converter):
    email_template_folder = 'emails'
    to_email = 'cs@elsanow.io'

    @staticmethod
    def get_package_name(membership, lang='en'):
        return ORDER_DESCRIPTION.get(lang, {}).get(membership, '')

    @staticmethod
    def get_web_tracking_data(crm_id):
        return TrackingLeadSource.get_tracking_data(crm_id)

    @staticmethod
    def is_mobile(request):
        mobile_agent_re = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)
        if mobile_agent_re.match(request.META.get('HTTP_USER_AGENT', '')):
            return True
        else:
            return False

    @staticmethod
    def get_discount_percent(discount_code, currency, amt, membership):
        try:
            return DiscountFirst(discount_code, currency).re_calulate_discount(amt, membership)
        except:
            logger.exception('get_discount_percent')
            return 0

    @staticmethod
    def get_first_discount_single_membership_info_dict(membership, discount_code='', currency=''):
        discount_first = DiscountFirst(discount_code, currency)
        return discount_first.get(membership)

    def get_first_discount_amount_and_description(self, membership, discount_code='', currency=''):
        _ = self.get_first_discount_single_membership_info_dict(membership, discount_code=discount_code,
                                                                currency=currency)
        if currency == 'usd':
            return _['order_description'], _['usd']
        return _['order_description'], _['discount_price']

    def get_final_amount_and_description(self, membership, *args, **kwargs):
        return self.get_first_discount_amount_and_description(membership, *args, **kwargs)

    @staticmethod
    def get_web_tracking_lead_source(crm_id):
        return TrackingLeadSource.get_tracking_lead_source(crm_id)

    def handle_referral(self, crm_id, lead_source, method, user_info, payment_info, discount_info, campaign_info):
        lead_id = crm_id
        web_tracking_lead_source = campaign_info.get('web_tracking_lead_source', '')
        if not web_tracking_lead_source:
            web_tracking_lead_source = self.get_web_tracking_lead_source(lead_id)
            campaign_info['web_tracking_lead_source'] = web_tracking_lead_source
        if web_tracking_lead_source.startswith('REFERRAL_'):
            referral_id = web_tracking_lead_source[9:]
            campaign_info['lead_source'] = 'REFERRAL'
            campaign_info['referral_id'] = referral_id
            try:
                referral_link = Referral.get_referral_link(referral_id)
                ReferralPayment.new(crm_id=crm_id, referral_id=referral_id,
                                    email=user_info.get('email'), phone=user_info.get('phone'),
                                    membership=discount_info.get('membership'),
                                    amount=discount_info.get('amount'),
                                    currency=discount_info.get('currency', 'USD'),
                                    voucher=discount_info.get('voucher', [''])[0],
                                    referral_link=referral_link,
                                    )
            except:
                logger.error('saving referral payment fail')

    @pf.run_async_in_thread
    def save_payment(self, crm_id, lead_source, method, user_info, payment_info, discount_info, campaign_info,
                     package_dict={}):
        try:
            self.handle_referral(crm_id, lead_source, method, user_info, payment_info, discount_info, campaign_info)
            user_info['crm_id'] = crm_id
            payment_info['method'] = method

            SuccessPayment.new(crm_id=crm_id, lead_source=lead_source, method=method, user_info=user_info,
                               discount_info=discount_info, payment_info=payment_info,
                               campaign_info=campaign_info)
            # Send data to direct-sales server
            # send_data_to_dsm_server(crm_id=crm_id, lead_source=lead_source, method=method.lower(),
                                    # user_info=user_info, discount_info=discount_info) # stop it
            # Other post payment process (Affiliate, ....)
            # Affiliate.postback(lead_source, web_tracking_lead_source, lead_id, payment_info, method=method.upper()
            #                    , close='won')
            logger.info(f'save_payment finish')
        except Exception as eee:
            email_sender.send_mail(settings.ADMIN_MAILS, 'Success payment saving', f'Error: {eee}', bcc_to_admins=False)
            logger.exception('save_payment')
            raise

    def get_email_template(self, name, to_email, voucher_list, discount_code, country, **kwargs):
        if country == 'VN':
            plaintext_file = f'{self.email_template_folder}/voucher-vn.txt'
            htmly_file = f'{self.email_template_folder}/voucher-vn.html'
        elif country == 'TH':
            plaintext_file = f'{self.email_template_folder}/voucher-th.txt'
            htmly_file = f'{self.email_template_folder}/voucher-th.html'
        elif country == 'JP':
            plaintext_file = f'{self.email_template_folder}/voucher-jp.txt'
            htmly_file = f'{self.email_template_folder}/voucher-jp.html'
        else:
            plaintext_file = f'{self.email_template_folder}/voucher-en.txt'
            htmly_file = f'{self.email_template_folder}/voucher-en.html'
        return plaintext_file, htmly_file

    def get_email_presale_template(self, name, to_email, discount_code, country, **kwargs):
        if country == 'TH' or discount_code.startswith('TH'):
            plaintext_file = f'{self.email_template_folder}/elsa-professional/welcome-th.txt'
            htmly_file = f'{self.email_template_folder}/elsa-professional/welcome-th.html'
            subject = 'ยืนยันสิทธิ์การเข้าใช้งาน ELSA Professional ล่วงหน้าของคุณแล้ว'
        else:
            plaintext_file = f'{self.email_template_folder}/elsa-professional/welcome-vn.txt'
            htmly_file = f'{self.email_template_folder}/elsa-professional/welcome-vn.html'
            subject = 'ELSA Speak - Xác nhận đơn đặt trước gói học ELSA Professional'
        return plaintext_file, htmly_file, subject

    def send_email_custom_template(self, name, to_email, voucher_list, discount_code, country, **kwargs):
        try:
            plaintext_file, htmly_file = kwargs['email_text_template_file'], kwargs['email_html_template_file']
            subject = kwargs.get('subject') or 'Welcome to ELSA Speak'
            plaintext = get_template(plaintext_file)
            htmly = get_template(htmly_file)
            d = {'name': name, 'voucher_list': voucher_list, 'discount_code': discount_code, 'customer_email': to_email,
                 **kwargs}

            from_email = settings.EMAIL_HOST_USER
            to_list = [parse.unquote(to_email), self.to_email]
            text_content = plaintext.render(d)
            html_content = htmly.render(d)
            email_sender.send_mail_v2_async(to_list, subject, text_content, html_content)
        except:
            logger.exception("Send Custom Email failed")

    def send_email(self, name, to_email, voucher_list, discount_code, country, **kwargs):
        try:
            subject = 'Welcome to ELSA Speak'
            to_list = [parse.unquote(to_email), self.to_email]
            plaintext_file, htmly_file = self.get_email_template(name, to_email, voucher_list, discount_code, country, **kwargs)
            plaintext = get_template(plaintext_file)
            htmly = get_template(htmly_file)
            d = {'name': name, 'voucher_list': voucher_list, 'discount_code': discount_code, 'customer_email': to_email, 'country': country, **kwargs}

            text_content = plaintext.render(d)
            html_content = htmly.render(d)
            email_sender.send_mail_v2_async(to_list, subject, text_content, html_content)
        except:
            logger.exception("Send Email failed")

    def send_email_presale(self, name, to_email, discount_code, country, **kwargs):
        try:
            to_list = [parse.unquote(to_email), self.to_email]
            plaintext_file, htmly_file, subject = self.get_email_presale_template(name, to_email, discount_code, country, **kwargs)
            plaintext = get_template(plaintext_file)
            htmly = get_template(htmly_file)
            d = {'name': (name if name else 'customer')}

            text_content = plaintext.render(d)
            html_content = htmly.render(d)
            email_sender.send_mail_v2_async(to_list, subject, text_content, html_content)
        except:
            logger.exception("Send Email failed")

    def send_email_bogosa(self, name, to_email, voucher_list, discount_code, country, **kwargs):
        try:
            plaintext_file = f'{self.email_template_folder}/bogo-sa/voucher-en.txt'
            htmly_file = f'{self.email_template_folder}/bogo-sa/voucher-en.html'
            plaintext = get_template(plaintext_file)
            htmly = get_template(htmly_file)
            d = {
                'name': name,
                'voucher_list': voucher_list,
                'discount_code': discount_code,
                'customer_email': to_email,
                **kwargs
            }
            subject, from_email = 'Welcome to ELSA Premium', settings.EMAIL_HOST_USER
            to_list = [parse.unquote(to_email), self.to_email]
            text_content = plaintext.render(d)
            html_content = htmly.render(d)
            email_sender.send_mail_v2_async(to_list, subject, text_content, html_content)
        except:
            logger.exception("Send Email BOGOSA failed")

    @staticmethod
    def gen_voucher_bogo(membership, quantity, discount_code, method=''):
        prefix = discount_code
        voucher_dict = {}
        buy1get1 = BUY1GET1.check_buy1get1(discount_code, membership, quantity, method=method)
        for item in buy1get1:
            if item['membership'] not in voucher_dict:
                voucher_dict.update(voucher_util.gen_voucher_list(item['membership'], item['quantity'], 100, prefix, 0))
            else:
                _voucher_dict = voucher_util.gen_voucher_list(item['membership'], item['quantity'], 100, prefix, 0)
                voucher_dict[item['membership']].extend(
                    _voucher_dict[item['membership']]
                )

        return voucher_dict

    @staticmethod
    def gen_voucher_bogosa(membership, quantity, discount_code):
        voucher_dict = {}
        voucher_dict.update(voucher_util.gen_voucher_list(membership, quantity, 100, discount_code, 0, product_type='ELSA_SPEAK+SPEECH_ANALYZER'))

        return voucher_dict

    @staticmethod
    def translate(membership, lang):
        return ORDER_DESCRIPTION.get(lang, {}).get(membership, membership.replace('_', ' '))

    def list_from_dict(self, data, add_membership_info=False, lang='en'):
        if type(data) is dict:
            if not add_membership_info:
                return list(flatten(data.values()))
            else:
                data_new = []
                for key, value in data.items():
                    if type(value) in (list, tuple):
                        data_new.extend([f'{v} ({self.translate(key, lang)})' for v in value])
                    else:
                        data_new.extend([f'{value} ({self.translate(key, lang)})'])
                return data_new
        else:
            return data

    @pf.run_async_in_thread  # to avoid customers have to wait to long
    @pf.exception_catch  # to stop raising exception
    @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
    @pf.create_exception_log_decorator(logger=logger,
                                       pre_message='Exception while working with gsheet',
                                       pos_message='TODO: manual re-run the above function')
    @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
    def post_to_rev_tracking_global(self, *args, **kwargs):
        gsheet.post_to_rev_tracking_paypal(*args, **kwargs)

    @pf.run_async_in_thread  # to avoid customers have to wait to long
    @pf.exception_catch  # to stop raising exception
    @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
    @pf.create_exception_log_decorator(logger=logger,
                                       pre_message='Exception while working with gsheet',
                                       pos_message='TODO: manual re-run the above function')
    @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
    def post_to_gsheet_global(self, *args, **kwargs):
        gsheet.post_to_gsheet_paypal(*args, **kwargs)

    @pf.run_async_in_thread  # to avoid customers have to wait to long
    @pf.exception_catch  # to stop raising exception
    @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
    @pf.create_exception_log_decorator(logger=logger,
                                       pre_message='Exception while working with gsheet',
                                       pos_message='TODO: manual re-run the above function')
    @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
    def post_to_rev_tracking_vietnam(self, *args, **kwargs):
        gsheet.post_to_rev_tracking_payoo(*args, **kwargs)

    @pf.run_async_in_thread  # to avoid customers have to wait to long
    @pf.exception_catch  # to stop raising exception
    @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
    @pf.create_exception_log_decorator(logger=logger,
                                       pre_message='Exception while working with gsheet',
                                       pos_message='TODO: manual re-run the above function')
    @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
    def post_to_gsheet_vietnam(self, *args, **kwargs):
        gsheet.post_to_gsheet_payoo(*args, **kwargs)


class BaseVoucherPayment(BasePayment):
    _method = ''
    voucher_dict = {}
    voucher_dict_bogo = {}
    voucher_dict_discount_bogo = {}
    voucher_list = []
    external_codes = {}
    package_dict = {}

    @staticmethod
    def post_to_dynamodb(order_no, discount_percent, voucher_list, customer_email, discount_code,
                                      membership, package_dict={}):
        voucher_util.post_to_dynamodb(order_no, discount_percent, voucher_list, customer_email, str(discount_code),
                                      str(membership), package_dict=package_dict)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Start new pointers to avoid missing re-assignment later
        self.voucher_dict = {}
        self.voucher_dict_bogo = {}
        self.voucher_dict_discount_bogo = {}
        self.voucher_list = []
        self.external_codes = {}
        self.package_dict = {}

    def free_voucher(self, membership_param='three_months_credit', prefix='COVID', is_new=False):
        """
        2 days expire free voucher
        :param membership_param:
        :param prefix:
        :param is_new: only_new_users
        :return:
        """
        discount_code = prefix
        quantity = 1
        discount_percent = 100
        amt = 0

        d = timezone.now() + datetime.timedelta(days=2)
        expire_at = d.strftime('%Y%m%d')
        voucher_dict = voucher_util.gen_voucher_list(membership_param, quantity, discount_percent, discount_code, amt,
                                                     expire_at=expire_at, is_new=is_new, prevent_multiple_free=True)
        return self.list_from_dict(voucher_dict, False)

    def get_fail_template(self, customer_country):
        if customer_country == 'VN':
            page_template = 'pages/paypal-vn.html'
        elif customer_country == 'JP':
            page_template = 'pages/paypal-jp.html'
        elif customer_country == 'TH':
            page_template = 'pages/paypal-th.html'
        else:
            page_template = 'pages/paypal.html'
        return page_template

    def get_template(self, customer_country):
        if customer_country == 'VN':
            page_template = 'pages/payment/new-vn.html'
        elif customer_country == 'JP':
            page_template = 'pages/payment/new-jp.html'
        elif customer_country == 'TH':
            page_template = 'pages/payment/new-th.html'
        elif customer_country == 'ID':
            page_template = 'pages/payment/new-id.html'
        else:
            page_template = 'pages/payment/new-en.html'
        return page_template

    def success_payment(self, order_no, crm_id, _type, customer_name, customer_country, customer_email, phone,
                        lead_source, discount_code, price_reducing_code, membership, quantity, amount, currency, device,
                        method, payment_info, check_voucher_created=True, **kwargs):
        language = kwargs.get('language', '')
        voucher_created = False
        if check_voucher_created:
            try:
                voucher_created = voucher_util.check_voucher_created(order_no)
            except Exception as e:
                logger.exception("check_voucher_created {}".format(order_no))

        if not voucher_created:
            ratio, usd_amount = self.ratio_convert_to_usd(amount, currency)
            discount_percent = self.get_discount_percent(discount_code, currency, amount, membership)
            if price_reducing_code:
                try:
                    DiscountCode.count_apply(price_reducing_code)
                    discount_second = DiscountSecond(price_reducing_code)
                    discount_second.mark_unique_code_used(membership=membership, method=method,
                                                          price=amount, prefix=discount_code, lead_source=lead_source)
                except:
                    # TODO: Monitoring dashboard (doc/sentry link/alert/inhouse log tool)
                    logger.exception('Handle second discount')

            self.voucher_dict = voucher_util.gen_voucher_list(membership, quantity, discount_percent, discount_code,
                                                              usd_amount)
            voucher_list = self.list_from_dict(self.voucher_dict, add_membership_info=True, lang='en')
            self.voucher_dict_bogo = self.gen_voucher_bogo(membership, quantity, discount_code, method=self._method)
            voucher_list_bogo = self.list_from_dict(self.voucher_dict_bogo, add_membership_info=True, lang='en')
            _membership_amount = usd_amount
            formatted_date = datetime.datetime.now().strftime("%Y-%m-%d")
            package_dict = {
                membership: {
                    'quantity': quantity,
                    'amount': amount,
                    'currency': currency,
                    'vouchers': voucher_list,
                    'usd': usd_amount,
                    'usd_ratio': ratio,
                    'product_type': product_code_to_product_type(membership, None)
                }
            }
            for name in self.voucher_dict_bogo:
                # TODO: if buy 1 and get the same membership? -> change package dict to rows (OR merge - DONE)
                if name not in package_dict:
                    package_dict[name] = {
                        'quantity': 1,
                        'price': 0,
                        'amount': 0,
                        'currency': currency,
                        'vouchers': self.voucher_dict_bogo[name],
                        'usd': 0,
                        'usd_ratio': 1,
                        'product_type': product_code_to_product_type(name, None)
                    }
                else:
                    package_dict[name]['vouchers'] += self.voucher_dict_bogo[name]

            self.voucher_list = voucher_list + voucher_list_bogo
            self.package_dict = package_dict
            voucher_util.post_to_dynamodb(order_no, discount_percent, self.voucher_list, customer_email, str(discount_code),
                                          str(membership), package_dict=package_dict)

            self.post_to_rev_tracking_global(order_no, discount_percent, self.voucher_list, customer_email,
                                             discount_code,
                                             membership, _membership_amount, formatted_date=formatted_date,
                                             device=device,
                                             price_reducing_code=price_reducing_code, method=method,
                                             package_dict=package_dict,
                                             lead_source=lead_source, country=customer_country, language=language)
            self.post_to_gsheet_global(order_no, discount_percent, self.voucher_list, customer_email, discount_code,
                                       membership, _membership_amount, formatted_date=formatted_date, device=device,
                                       price_reducing_code=price_reducing_code, method=method,
                                       package_dict=package_dict,
                                       lead_source=lead_source, country=customer_country, language=language)

            self.save_payment(crm_id, lead_source, method.lower(),
                              user_info={'name': customer_name, 'email': customer_email, 'phone': phone,
                                         'type': _type, 'country': customer_country},
                              payment_info=payment_info,
                              discount_info={'voucher': self.voucher_list, 'membership': membership,
                                             'amount': amount, 'currency': currency,
                                             'discount_code': discount_code,
                                             'price_reducing_code': price_reducing_code,
                                             'usd': usd_amount,
                                             'usd_ratio': ratio,
                                             },
                              campaign_info={},
                              package_dict=package_dict)
            return self.voucher_list

        return voucher_util.get_voucher_list(order_no)

    def auto_redeem(self, crm_id, voucher_dict, order_id, membership):
        try:
            data = None
            if order_id is not None:
                data = Subscription.get(order_id=order_id)
                if data is None:
                    # Vietnam subscription: Subscription record was created before the user is redirected to payment
                    # page so there is no order_id
                    data = Subscription.get(crm_id=crm_id, is_success=False, membership=membership)

            if data is None:
                email_sender.send_mail_async(settings.ADMIN_MAILS, 'auto_redeem',
                                             f"Can't find auto_redeem with [crm_id] {crm_id}, "
                                             f" [membership] {membership}, [order_id] {order_id}")
                # check if wrong membership
                data = Subscription.get(crm_id=crm_id, is_success=False)
                if data is not None:
                    # clone the exists and continue
                    logger.warning(f'find auto redeem [order_id] {order_id} [crm_id] {crm_id} '
                                   f'with wrong [membership] {membership} [current_membership] {data.membership}')
                    data = Subscription.clone(data)
                    data.membership = membership

            flag = False
            if data is not None:
                voucher_codes = voucher_dict[membership]
                if len(voucher_codes) > 0:
                    voucher_code = voucher_codes[0]
                    json_data = data.data
                    user_ip = json_data.get('user_ip')
                    session_token = json_data.get('session_token')
                    if len(user_ip) > 0 and len(session_token) > 0:
                        response = handle_redeem(voucher_code,
                                                 user_ip=json_data.get('user_ip'),
                                                 session_token=json_data.get('session_token'))
                        data.order_id = order_id
                        if response is None:
                            data.reason = 'Service is not available'
                        elif 200 <= response.status_code < 300:
                            json_data['session_token'] = ''
                            data.is_success = True
                            data.voucher_code = voucher_code
                            data.reason = ''
                            data.data = json_data
                            flag = True
                        else:
                            logger.info(f'auto redeem failed [{response.status_code}] {response.text}')
                            data.reason = f'text: {response.text} - status_code {response.status_code}'
                    else:
                        data.reason = 'No session_token or user_ip'
                else:
                    data.reason = 'No voucher_code'
                data.save()
                logger.info(f'apply auto redeem [crm_id] {crm_id} [voucher_dict] {voucher_dict} [order_id] {order_id} [package] {membership} [status] {flag} [reason] {data.reason}')
            return flag
        except Exception as e:
            email_sender.send_mail_async(settings.ADMIN_MAILS, 'auto_redeem', f'Error: {e}')
            logger.exception(f'auto redeem [crm_id] {crm_id} [membership] {membership} [order_id] {order_id}: {str(e)}')
            return False


    def auto_redeem_upgrade(self, prefix, membership, user_id, price, product_type, site_code, discount, **kwargs):
        # {
        #     "is_error": false,
        #     "message": "Successfully",
        #     "response": {
        #         "message": "Subscription one_year_credit added to your account",
        #         "voucher": "VNTELGNTDMNDBGA2Q"
        #     }
        # }
        is_upgrade = False
        try:
            if "PREMIUM" in product_type:
                membership = membership.split("_premium")[0]
            if "PREMIUM" in product_type or "ELSA_SPEAK" == product_type:
                is_upgrade = True
            if "AI_ROLE_PLAY_SA" == product_type:
                membership = membership.split("_ai_role_play_sa")[0]

            data = payment_portal.voucher_auto_redeem(prefix, membership, user_id, price, product_type, is_upgrade=is_upgrade, site_code=site_code, discount=discount, **kwargs)
            logger.info(f"auto redeem respones: {data}")
            if not data['is_error']:
                return data['response']
            else:
                logger.error(data['message'])
                email_sender.send_mail_async(settings.ADMIN_MAILS, 'auto_redeem', f'Auto redeem upgrade flow for user {user_id} with {membership} package is not successful.')
                return False

        except Exception as e:
            email_sender.send_mail_async(settings.ADMIN_MAILS, 'auto_redeem', f'Error: {e}')
            logger.exception(f'auto redeem [crm_id] {user_id} [membership] {membership} | {str(e)}')
            return False

    def wait_for_auto_redeem(self, order_id):
        count = 0
        while True:
            try:
                is_success = self.check_auto_redeem_success(order_id)
            except:
                is_success = False
            if is_success:
                break
            else:
                count += 1
                if count > 30:
                    raise ValueError('Timeout')
                time.sleep(1)

    def check_auto_redeem_success(self, order_id):
        data = Subscription.get(order_id=order_id)
        if data is not None:
            return data.is_success
        else:
            return False

    def get_product_types(self, package_dict):
        try:
            return [value.get('product_type', '') for key, value in package_dict.items()]
        except:
            logger.exception(f'get_product_types {package_dict}')
            return []