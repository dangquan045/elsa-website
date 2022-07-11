import base64
import datetime
import json
import logging
import time
import uuid
from urllib import parse

from django.conf import settings
from django.contrib.admin.utils import flatten
from django.http import HttpResponse
from django.template.loader import get_template
from django.views import View

from elsawebsite.discount_plan import DiscountFirst, BUY1GET1, ORDER_DESCRIPTION, PACKAGES
from elsawebsite.exception import PostToGoogleSheetError
from elsawebsite.utils.dsm_client import send_data_to_dsm_server
from elsawebsite.utils.s3 import Converter
from helper import profile as pf

from api.models import SuccessPayment, TrackingLeadSource, Referral, ReferralPayment
from elsawebsite.utils import gsheet, voucher_util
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
    def save_payment(self, crm_id, lead_source, method, user_info, payment_info, discount_info, campaign_info):
        try:
            self.handle_referral(crm_id, lead_source, method, user_info, payment_info, discount_info, campaign_info)
            user_info['crm_id'] = crm_id
            payment_info['method'] = method

            SuccessPayment.new(crm_id=crm_id, lead_source=lead_source, method=method, user_info=user_info,
                               discount_info=discount_info, payment_info=payment_info,
                               campaign_info=campaign_info)
            # Send data to direct-sales server
            send_data_to_dsm_server(crm_id=crm_id, lead_source=lead_source, method=method.lower(),
                                    user_info=user_info, discount_info=discount_info)
            # Other post payment process (Affiliate, ....)
            # Affiliate.postback(lead_source, web_tracking_lead_source, lead_id, payment_info, method=method.upper()
            #                    , close='won')
            logger.info(f'save_payment finish')
        except Exception as eee:
            email_sender.send_mail(settings.ADMIN_MAILS, 'Success payment saving', f'Error: {eee}')
            logger.exception('save_payment')
            raise

    def send_email(self, name, to_email, voucher_list, discount_code, country, **kwargs):
        try:
            if country == 'VN':
                plaintext = get_template(f'{self.email_template_folder}/voucher-vn.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-vn.html')
            elif country == 'JP':
                plaintext = get_template(f'{self.email_template_folder}/voucher-jp.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-jp.html')
            else:
                plaintext = get_template(f'{self.email_template_folder}/voucher-en.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-en.html')

            d = {'name': name, 'voucher_list': voucher_list, 'discount_code': discount_code, 'customer_email': to_email,
                 **kwargs}

            subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
            to_list = [parse.unquote(to_email), self.to_email]
            text_content = plaintext.render(d)
            html_content = htmly.render(d)
            email_sender.send_mail_v2_async(to_list, subject, text_content, html_content)
        except:
            logger.exception("Send Email failed")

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


class BaseGlobalPayment(BasePayment):
    pass