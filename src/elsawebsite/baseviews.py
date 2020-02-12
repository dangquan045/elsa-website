import re
import uuid

from django.contrib.admin.utils import flatten
from django.http import HttpResponseRedirect, HttpResponse
from django.shortcuts import render
from django.utils.http import is_safe_url

from .exception import *
from helper import profile as pf
from influencers.models import Influencer
import boto3
import datetime
import json
import logging
import gspread
import os
import requests
import time

from boto3.dynamodb.conditions import Key
from oauth2client.service_account import ServiceAccountCredentials
from django.utils import timezone
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from django.core.mail import EmailMultiAlternatives
from django.template.loader import get_template
from django.views import View
from .utils import gsheet, zoho, payment_portal, discount, interval
from zohoelsa.models import Leads, LeadsFake
from discount.models import DiscountCode
reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')
log_cookie_all_view_function = pf.create_log_cookie_decorator_for_class(logger=logger,
                                                                        pre_message='Visiting cookie log on pre-payment view',
                                                                        pos_message='Useful for tracking user')


class BaseView(View):
    @staticmethod
    def code_applied(price_reducing_code):
        if price_reducing_code:
            DiscountCode.count_apply(price_reducing_code)

    @staticmethod
    def redirect_url(request):
        redirect_url = request.META.get('HTTP_REFERER', '/')
        if not is_safe_url(redirect_url, allowed_hosts={'elsaspeak.com'}, require_https=True):
            logger.warning(f'redirect url {redirect_url} is not safe')
            redirect_url = '/'
        return redirect_url

    @staticmethod
    def get_zoho_token():
        return zoho.get_zoho_token()

    @staticmethod
    def get_amount(membership, *args, **kwargs):
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '865000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        return order_description, amount_order

    @staticmethod
    def generate_momo_url(*args, **kwargs):
        return payment_portal.generate_momo_url(*args, **kwargs)

    @staticmethod
    def generate_payoo_params(*args, **kwargs):
        return payment_portal.generate_payoo_params(*args, **kwargs)

    @staticmethod
    def generate_payoo_order(*args):
        return payment_portal.generate_payoo_order(*args)

    @staticmethod
    def is_mobile(request):
        mobile_agent_re = re.compile(
            r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if mobile_agent_re.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    @staticmethod
    def update_lead_address_database(record_id, address):
        try:
            lead = Leads.objects.get(CRMID=record_id)
            lead.address = address
            lead.save()
        except Exception as e:
            logger.exception(f"Failed saving lead (id {record_id})")

    def update_lead_address_crm(self, *args, **kwargs):
        return zoho.update_lead_address(*args, **kwargs)

    def create_lead_crm(self, *args, **kwargs):
        return zoho.create_lead_crm(*args, **kwargs)

    def create_lead_database(self, name, phone, email, lead_source, membership,
                             facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='',
                             gclid_field='', **kwargs):
        lead = Leads(
            email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
            utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign,
            utm_content=utm_content, utm_term=utm_term, extra_col=json.dumps(kwargs)
        )
        try:
            logger.info(f"Sync lead to database {lead.id}")
            lead.save()
        except:
            logger.error(f"Fail sync lead to database {lead.id}")

        return lead

    def create_lead_fake(self, crm_id_fake, name, phone, email, lead_source, membership,
                        facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='',
                        gclid_field='', extra_crmid= '', **kwargs):
        lead = LeadsFake(
            crmid_fake=crm_id_fake,  email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
            utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign,
            utm_content=utm_content, utm_term=utm_term, extra_crmid= extra_crmid,extra_col=json.dumps(kwargs)
        )
        try:
            logger.info(f"Sync lead fake to database {lead.id}")
            lead.save()
        except Exception as e:
            logger.error(f"Fail sync lead fake to database {str(e)}")

        return lead
    # end

    def check_phone_submit(self, phone, lead_source=''):
        """
        Check if this phone has submit today
        """
        check = Leads.objects.filter(phone=phone).last()
        logger.info("Leads.objects.filter(phone=phone).last(): %s" % check)
        if check and lead_source != 'AT':
            now = timezone.now()
            time_check = now.replace(tzinfo=None) - check.created
            if time_check.total_seconds() / 60 < 840:
                return check
        return False

    def update_lead_cod(self, request):
        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        city = request.GET.get('city', '')
        district = request.GET.get('district', '')
        ward = request.GET.get('ward', '')
        note = request.GET.get('note', '')
        payment_method = request.GET.get('payment_method')

        if record_id:
            self.update_lead_address_database(record_id, street)
            self.update_lead_address_crm(record_id, street, date, city, district, ward)
            return payment_method
        else:
            raise ValueError('no record id')

    def update_lead_package(self, lead, membership):
        try:
            if lead.membership != membership:
                zoho.update_crm_field_lead(lead.CRMID, 'Package', membership)
                lead.membership = membership
                lead.save()
        except:
            pass

    def validate_form(self, phone, name):
        # ------------ Validate Form ----------
        message = []
        validate_status = True

        if len(name) == 0:
            validate_status = False
            message.append('empty_name')
        elif len(name) > 80:
            validate_status = False
            message.append('max_name')
        if not re.match(r"^[+]*[(]{0,1}[0-9]{1,4}[)]{0,1}[-\s\./0-9]*$", phone):
            validate_status = False
            message.append('wrong_phone_format')

        return {'status': validate_status, 'message': message}


class BasePaymentView(BaseView):
    gsheet_client = None
    email_template_folder = 'emails'
    to_email = 'vien@elsanow.io'
    method = 'paypal'

    @staticmethod
    def get_discount_percent(membership, amt):
        if membership == 'lifetime_membership':
            return 78.47
        elif membership == 'one_year_credit':
            return 12.65
        elif membership == 'six_months_credit':
            return 10
        elif membership == 'three_months_credit':
            return 0
        elif membership == 'one_month_credit':
            return 0

    @staticmethod
    def get_dynamodb_table():
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        return dynamodb.Table(settings.TABLE_NAME)

    @staticmethod
    def get_session_token():
        LOGIN_URL = settings.VOUCHER_LOGIN_URL
        TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN}
        body = {"email": "voucher@elsanow.io", "password": "vienvien2elsa"}
        response = requests.post(LOGIN_URL, headers=headers, json=body, verify=False)
        if response.status_code == 200:
            session_token = json.loads(response.text)['session']
            return session_token

    @staticmethod
    def get_voucher(session_token, voucher_json):
        VOUCHER_URL = settings.VOUCHER_CREATION_URL
        TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "x-session-token": session_token}
        body = voucher_json

        try:
            response = requests.post(
                VOUCHER_URL, headers=headers, json=body, verify=False)
            obj = json.loads(response.text)
            return obj["vouchers"]
        except:
            raise Exception(
                '[500] Internal Server Error. Please contact support@elsanow.io')

    def send_email(self, name, to_email, voucher_list, discount_code, country, **kwargs):
        try:
            if country == 'VN':
                plaintext = get_template(f'{self.email_template_folder}/voucher-vn.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-vn.html')
            elif country == 'JP':
                plaintext = get_template(f'{self.email_template_folder}/voucher-jp.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-jp.html')
            elif country == 'TH':
                plaintext = get_template(f'{self.email_template_folder}/voucher-th.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-th.html')
            else:
                plaintext = get_template(f'{self.email_template_folder}/voucher-en.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-en.html')
            d = {'name': name, 'voucher_list': voucher_list, 'discount_code': discount_code, 'customer_email': to_email,
                 **kwargs, **self.conditions(), **self.raffle(to_email)}
            print(d)
            subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
            # to_list = ['vien@elsanow.io', to_email]
            to_list = [to_email, self.to_email]
            text_content = plaintext.render(d)
            html_content = htmly.render(d)
            msg = EmailMultiAlternatives(subject, text_content, from_email, to_list)
            msg.attach_alternative(html_content, "text/html")
            msg.send()
        except Exception as e:
            logger.exception("Send Email failed")

    def post_to_dynamodb(self, tx, discount_percent, voucher_list, customer_email, discount_code, membership):
        table = self.get_dynamodb_table()
        now = datetime.datetime.now()
        formatted_date = now.strftime("%Y-%m-%d %H:%M")

        for voucher in voucher_list:
            table.put_item(
                Item={
                    'Transaction_ID': tx,
                    'membership_type': membership,
                    'discount_code': discount_code,
                    'voucher': voucher,
                    'discount_percent': str(discount_percent),
                    'customer_email': customer_email,
                    'date': formatted_date
                }
            )

    def get_voucher_list(self, tx):
        voucher_list = []
        table = self.get_dynamodb_table()
        response = table.query(
            KeyConditionExpression=Key('Transaction_ID').eq(tx)
        )
        for i in range(0, response['Count']):
            voucher_list.append(response['Items'][0]['voucher'])
        return voucher_list

    def get_voucher_dict(self, tx):
        voucher_list = {}
        table = self.get_dynamodb_table()
        response = table.query(
            KeyConditionExpression=Key('Transaction_ID').eq(tx)
        )
        print(response['Items'], response['Count'])
        for item in response['Items']:
            key = item['membership_type']
            if key in voucher_list:
                voucher_list[key].append(item['voucher'])
            else:
                voucher_list[key] = [item['voucher']]
        return voucher_list

    def check_voucher_created(self, tx):
        table = self.get_dynamodb_table()
        response = table.query(
            KeyConditionExpression=Key('Transaction_ID').eq(tx)
        )
        if response['Count'] == 0:
            return False
        return True

    def wait_for_voucher(self, tx):
        count = 0
        while True:
            try:
                voucher_created = self.check_voucher_created(tx)
            except:
                voucher_created = False
            if voucher_created:
                break
            else:
                count += 1
                if count > 30:
                    raise ValueError('Timeout')
                time.sleep(1)

    def get_voucher_json(self, membership, quantity, discount_percent, discount_code, amt):
        voucher_json = {
            "name": "automated_voucher",
            "type": "subscription",
            "value": str(membership),
            "quantity": int(quantity),
            "expire_at": '30180914',
            "number_of_uses": 1,
            "allow_multiple": True,
            "discount": str(discount_percent),
            "prefix": str(discount_code).replace(" ", "_"),
            "price": float(amt)
        }
        return voucher_json

    def convert_to_usd(self, amount, currency='usd'):
        if currency == 'vnd':
            return self.convert_vnd_to_usd(amount)
        elif currency == 'thb':
            return self.convert_thb_to_usd(amount)
        else:
            return amount

    def convert_vnd_to_usd(self, amount):
        usd_amount = int(amount) / 23250
        return round(usd_amount, 2)

    def convert_thb_to_usd(self, amount):
        usd_amount = int(amount) / 30.26
        return round(usd_amount, 2)

    def get_gsheet_client(self):
        if not self.gsheet_client:
            DIRNAME = os.path.dirname(__file__)
            scope = ['https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive']
            creds = ServiceAccountCredentials.from_json_keyfile_name(
                os.path.join(DIRNAME, 'client_secret.json'), scope)
            self.gsheet_client = gspread.authorize(creds)
        return self.gsheet_client

    @pf.run_async_in_thread  # to avoid customers have to wait to long
    @pf.exception_catch  # to stop raising exception
    @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=('vien@elsanow.io',
                                                                                               'hung.vu@elsanow.io'))
    @pf.create_exception_log_decorator(logger=logger,
                                       pre_message='Exception while working with gsheet',
                                       pos_message='TODO: manual re-run the above function')
    @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
    def post_to_rev_tracking(self, *args, **kwargs):
        if self.method == 'paypal':
            gsheet.post_to_rev_tracking_paypal(*args, **kwargs)
        else:
            gsheet.post_to_rev_tracking_payoo(*args, **kwargs)

    @pf.run_async_in_thread  # to avoid customers have to wait to long
    @pf.exception_catch  # to stop raising exception
    @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=('vien@elsanow.io',
                                                                                               'hung.vu@elsanow.io'))
    @pf.create_exception_log_decorator(logger=logger,
                                       pre_message='Exception while working with gsheet',
                                       pos_message='TODO: manual re-run the above function')
    @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
    def post_to_gsheet(self, *args, **kwargs):
        if self.method == 'paypal':
            gsheet.post_to_gsheet_paypal(*args, **kwargs)
        else:
            gsheet.post_to_gsheet_payoo(*args, **kwargs)

    @staticmethod
    def bonus(price_reducing_code, membership=''):
        return discount.bonus(price_reducing_code, membership)

    @staticmethod
    def conditions():
        return interval.conditions.generate_condition()

    @staticmethod
    def raffle(email):
        return interval.conditions.raffle(email)

    def gen_voucher_list(self, membership, quantity, discount_percent, discount_code, amt):
        voucher_json = self.get_voucher_json(
            membership, quantity, discount_percent, discount_code, amt)
        session_token = self.get_session_token()
        voucher_list = self.get_voucher(session_token, voucher_json)
        return {membership: voucher_list}

    @staticmethod
    def translate(membership, lang):
        if lang == 'vi':
            return BasePaymentView.get_amount(membership)[0]
        else:
            return membership.replace('_', ' ')

    @staticmethod
    def list_from_dict(data, add_membership_info=False, lang='en'):
        if type(data) is dict:
            if not add_membership_info:
                return list(flatten(data.values()))
            else:
                data_new = []
                for key, value in data.items():
                    if type(value) in (list, tuple):
                        data_new.extend(
                            [f'{v} ({BasePaymentView.translate(key, lang)})' for v in value])
                    else:
                        data_new.extend([f'{value} ({BasePaymentView.translate(key, lang)})'])
                return data_new
        else:
            return data


class MultiMembership:
    @staticmethod
    def get_base_amount(membership, *args, **kwargs):
        # return BaseView.get_amount(membership)
        amount_order = '1995000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '895000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        return order_description, amount_order

    @staticmethod
    def break_memberships(membership):
        _memberships = membership.split(' and ')
        memberships = {}
        for _ in _memberships:
            info = _.split(' x ')
            number, name = info if len(info) > 1 else (1, info[0])
            memberships[name] = int(number)
        return memberships

    def get_amount(self, membership, *args, **kwargs):
        memberships = self.break_memberships(membership)
        result = {}
        discount_payoo_momo = 0
        for name in memberships:
            order_description, amount_order = self.get_base_amount(name)
            result[name] = (order_description, amount_order)
            if name in ('one_year_credit', 'lifetime_membership'):
                discount_payoo_momo = -30000

        order_description = ' and '.join(
            [f'{memberships[name]} x {result[name][0]}' for name in memberships if memberships[name]])
        amount_order = sum([int(result[name][1]) * memberships[name]
                           for name in memberships]) + discount_payoo_momo
        return order_description, str(amount_order)


class BasePaymentViewVN(MultiMembership, BasePaymentView):
    email_template_folder = 'emails/payment-new'
    to_email = 'cs@elsanow.io'
    method = 'payoo'

    def gen_voucher_list(self, membership, quantity, discount_percent, discount_code, amt):
        session_token = self.get_session_token()
        memberships = self.break_memberships(membership)
        voucher_list = {}
        for name in memberships:
            order_description, vn_amount_order = self.get_base_amount(name)
            usd_amount_order = self.convert_vnd_to_usd(vn_amount_order)
            voucher_json = self.get_voucher_json(
                membership, quantity, discount_percent, discount_code, usd_amount_order)
            voucher_list[name] = self.get_voucher(session_token, voucher_json)
            return voucher_list


@log_cookie_all_view_function
class BaseLead(BaseView):
    post_template = 'vn/pay_now_payment_POST.html'
    paypal_ID = '2PJCQ3AV6RLFA'
    add_payoo_param = True
    utm_source_default = ''
    lead_source_default = ''
    prefix_default = 'TELVI'
    allow_discount = True
    allow_paypal = True
    not_allow_cod = False

    def generate_payoo_params(self, *args, **kwargs):
        if self.add_payoo_param:
            return payment_portal.generate_payoo_params(*args, **kwargs)
        else:
            return {}

    def handle_registration_form(self, request):
        email = request.POST.get('email', '')
        membership = request.POST.get('membership', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        memberships = request.POST.get('memberships', '')
        lead_source = request.POST.get('lead_source', self.lead_source_default)
        facebook_adset = request.POST.get('facebook_adset', '')
        discount_code = request.POST.get('discount_code', self.prefix_default)
        gclid_field = request.POST.get('gclid_field', '')

        utm_source = request.POST.get('source', self.utm_source_default)
        utm_campaign = request.POST.get('campaign', '')
        utm_content = request.POST.get('content', '')
        utm_term = request.POST.get('term', '')

        # -----------------------------
        new_param = {
            'campaign_id': request.POST.get('campaign_id'),
            'adset_id': request.POST.get('adset_id'),
            'ads_id': request.POST.get('ad_id'),
        }
        email = settings.DEFAULT_USER_EMAIL if not re.match(
            r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)", email) else email
        if self.check_phone_submit(phone, lead_source):
            return HttpResponseRedirect('/')

        # save lead to database
        lead = self.create_lead_database(name, phone, email, lead_source, membership,
                    facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field, **new_param)
        try:
            crm_id = self.create_lead_crm(name, phone, email, lead_source, membership,
                        facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field, **new_param)
            lead.CRMID = crm_id
            try:
                lead.save()
            except:
                pass
        except:
            logger.exception('Add new lead to crm fail')
            crm_id = f"NONZOHO-{uuid.uuid4()}"
            lead_fake = self.create_lead_fake(crm_id, name, phone, email, lead_source, membership,
                    facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field, 'NEW', **new_param)
            try:
                lead.CRMID = crm_id
                lead.save()
            except:
                pass

            subject_email, from_email = f'CRM ID {crm_id} nonzoho', settings.EMAIL_HOST_USER
            content_email = 'Exception CRM ID fail with nonzoho'
            to_emails = ('cs@elsanow.io', 'hung.vu@elasnow.io',)
            try:
                self.send_email_await_long_time(subject_email, content_email, from_email, to_emails)
            except Exception as e:
                logger.exception(f'Exception when send email with crm_id {crm_id}')
                pass

        order_description, amount_order = self.get_amount(membership)
        return render(request, self.post_template,
                      {
                          'paypal_ID': self.paypal_ID,
                          'membership': membership,
                          'name': name,
                          'email': email,
                          'type': 'LEAD',
                          'phone': phone,
                          'record_id': crm_id,
                          'memberships': memberships,
                          'lead_source': lead_source,
                          'discount_code': discount_code,
                          'is_mobile': self.is_mobile(request),
                          'price': int(amount_order),
                          **self.generate_payoo_params(amount_order, order_description, membership, name, phone, email, crm_id,
                                                  discount_code),
                          # 'momo_url': self.generate_momo_url(crm_id, membership, amount_order,  # error! why?
                          #                                    order_description,
                          #                                    discount_code, email, phone,
                          #                                    name,
                          #                                    'LEAD'),  # can use crm_id as record_id only one time
                          **self.extra_params(request),
                          'allow_discount': self.allow_discount,
                          'allow_paypal': self.allow_paypal,
                          'not_allow_cod': self.not_allow_cod,
                      })

    @pf.run_async_in_thread # to avoid customers have to wait to long
    def send_email_await_long_time(self, subject, content, from_email, to_emails=()):
        try:
            if not to_emails:
                to_emails = ('vien@elsanow.io',)
            msg = EmailMultiAlternatives(subject, content, from_email, to_emails)
            msg.send()
        except Exception:
            pass

    def extra_params(self, request):
        return {}

    def get_momo_pay_url(self, request):
        membership = request.GET.get('membership', '')
        email = request.GET.get('email', '')
        record_id = request.GET.get('record_id', '')
        name = request.GET.get('name', '')
        phone = request.GET.get('phone', '')
        discount_code = request.GET.get('discount_code', '')
        _type = request.GET.get('type', 'LEAD')

        order_description, amount = self.get_amount(membership)
        try:
            return self.generate_momo_url(record_id, membership, amount, order_description,
                                          discount_code, email, phone, name, _type)
        except Exception as e:
            logger.error('Exception call momo url {}'.format(e))
            return 'https://elsaspeak.com'


@log_cookie_all_view_function
class BaseLeadView(MultiMembership, BaseLead):
    get_api = 'momo_url'  # (default) lead view can update momo url when price change (discount)

    def get(self, request):
        if self.get_api == 'momo_url' and request.GET.get('record_id'):
            pay_url = self.get_momo_pay_url(request)
            return HttpResponse(json.dumps({'pay_url': pay_url}), content_type='application/json')
        else:
            return HttpResponseRedirect('/')

    def post(self, request):
        return self.handle_registration_form(request)
