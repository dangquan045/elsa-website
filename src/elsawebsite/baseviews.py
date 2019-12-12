import re
import uuid

from django.http import HttpResponseRedirect
from django.shortcuts import render, redirect
from django.utils.http import is_safe_url

from .exception import *
from helper import profile as pf
from influencers.models import Influencer
import boto3
import botocore
import datetime
import json
import logging
import gspread
import os
import requests

from boto3.dynamodb.conditions import Key, Attr
from oauth2client.service_account import ServiceAccountCredentials
from django.utils import timezone
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from django.core.mail import EmailMultiAlternatives
from django.template.loader import get_template
from django.views import View
from .payment_portal_util import generate_momo_url, generate_payoo_order, generate_payoo_params
from elsawebsite.utils import (
    get_token, refresh_token
)
from zohoelsa.models import Leads
reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')
log_cookie_all_view_function = pf.create_log_cookie_decorator_for_class(logger=logger,
                                                                        pre_message='Visiting cookie log on pre-payment view',
                                                                        pos_message='Useful for tracking user')


class BaseView(View):
    @staticmethod
    def redirect_url(request):
        redirect_url = request.META.get('HTTP_REFERER', '/')
        if not is_safe_url(redirect_url, allowed_hosts={'elsaspeak.com'}, require_https=True):
            logger.warning(f'redirect url {redirect_url} is not safe')
            redirect_url = '/'
        return redirect_url

    @staticmethod
    def get_oauth_token():
        try:
            return get_token()
        except:
            return refresh_token()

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
        return generate_momo_url(*args, **kwargs)

    @staticmethod
    def generate_payoo_params(*args, **kwargs):
        return generate_payoo_params(*args, **kwargs)

    @staticmethod
    def generate_payoo_order(*args):
        return generate_payoo_order(*args)

    @staticmethod
    def is_mobile(request):
        mobile_agent_re = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if mobile_agent_re.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    @staticmethod
    def update_lead_database(record_id, address):
        try:
            lead = Leads.objects.get(CRMID=record_id)
            lead.address = address
            lead.save()
        except Exception as e:
            logger.exception("Failed saving lead (id {record_id})")

    def update_lead_crm(self, record_id, street, date, city='', district='', ward=''):
        try:
            oauth_token = self.get_oauth_token()
            headers = {"Authorization": "Zoho-oauthtoken " + oauth_token}
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                    "City": city,
                    "District": district,
                    "Ward": ward,
                }],
                "wf_trigger": "true"
            }
            requests.put(url, json=data, headers=headers)
        except:
            logger.exception("Failed saving lead (id {record_id})")

    def create_lead_crm(self, name, phone, email, lead_source, membership,
                        facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='', gclid_field='',
                        city='', district='', ward=''):
        url = "https://www.zohoapis.com/crm/v2/Leads"
        headers = {"Authorization": "Zoho-oauthtoken " + self.get_oauth_token()}
        if len(facebook_adset) < 3:
            account = ''
        elif facebook_adset[:3] == 'FA_':
            account = "US Account"
        else:
            account = "VN Account"
        data = {
            "data": [
                {
                    "Last_Name": name,
                    "Phone": phone,
                    "Email": email,
                    "Lead_Source": lead_source,
                    "Package": membership,
                    "FB_AD_SET": facebook_adset,
                    "UTM_Source": utm_source,
                    "UTM_Campaign": utm_campaign,
                    "UTM_Content": utm_content,
                    "UTM_Term": utm_term,
                    "GCLID_Field": gclid_field,
                    "Account": account,
                    "City": city,
                    "District": district,
                    "Ward": ward,
                }
            ]
        }
        response = requests.post(url, json=data, headers=headers)
        logger.info("Sync lead to ZohoCRM. URL: {} Data: {} headers: {} response.text: {}".format(
            url, data, headers, response.text))

        json_data = json.loads(response.text)["data"][0]
        return json_data['details']['id']

    def create_lead_database(self, name, phone, email, lead_source, membership,
                             facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='',
                             gclid_field=''):
        lead = Leads(
            email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
            utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign,
            utm_content=utm_content, utm_term=utm_term
        )
        try:
            logger.info(f"Sync lead to database {lead.id}")
            lead.save()
        except:
            logger.error(f"Fail sync lead to database {lead.id}")

        return lead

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
                return check.CRMID
        return False

    def update(self, request):
        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        city = request.GET.get('city', '')
        district = request.GET.get('district', '')
        ward = request.GET.get('ward', '')
        note = request.GET.get('note', '')
        payment_method = request.GET.get('payment_method')

        if record_id:
            self.update_lead_database(record_id, street)
            self.update_lead_crm(record_id, street, date, city, district, ward)
            return payment_method
        else:
            raise ValueError('no record id')

    def get_discount_code(self, request):
        return request.POST.get('discount_code', 'TELVI')


class BasePaymentView(BaseView):

    gsheet_client = None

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

    def check_voucher_created(self, tx):
        table = self.get_dynamodb_table()
        response = table.query(
            KeyConditionExpression=Key('Transaction_ID').eq(tx)
        )
        if response['Count'] == 0:
            return False
        return True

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
        body = {"email":"voucher@elsanow.io","password":"vienvien2elsa"}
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
            response = requests.post(VOUCHER_URL, headers=headers, json=body, verify=False)
            obj = json.loads(response.text)
            return obj["vouchers"]
        except:
            raise Exception('[500] Internal Server Error. Please contact support@elsanow.io')

    @staticmethod
    def send_email(name, to_email, voucher_list, discount_code, country):
        if country == 'VN':
            plaintext = get_template('emails/voucher-vn.txt')
            htmly = get_template('emails/voucher-vn.html')
        elif country == 'JP':
            plaintext = get_template('emails/voucher-jp.txt')
            htmly = get_template('emails/voucher-jp.html')
        else:
            plaintext = get_template('emails/voucher-en.txt')
            htmly = get_template('emails/voucher-en.html')
        d = {'name': name, 'voucher_list': voucher_list, 'discount_code':discount_code, 'customer_email': to_email}
        subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
        to_list = ['vien@elsanow.io', to_email]
        text_content = plaintext.render(d)
        html_content = htmly.render(d)
        msg = EmailMultiAlternatives(subject, text_content, from_email, to_list)
        msg.attach_alternative(html_content, "text/html")
        try:
            msg.send()
        except Exception as e:
            logger.debug("Send Email failed: ", e)
            logger.debug("Send Email failed: ", e)

    def post_to_dynamodb(self, tx, discount_percent, voucher_list, customer_email, discount_code, membership):
        table = self.get_dynamodb_table()
        now = datetime.datetime.now()
        formatted_date = now.strftime("%Y-%m-%d %H:%M")

        for voucher in voucher_list:
            table.put_item(
                Item={
                    'Transaction_ID' : tx,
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
        for i in range (0, response['Count']):
            voucher_list.append(response['Items'][0]['voucher'])
        return voucher_list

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
            scope = ['https://spreadsheets.google.com/feeds','https://www.googleapis.com/auth/drive']
            creds = ServiceAccountCredentials.from_json_keyfile_name(os.path.join(DIRNAME, 'client_secret.json'), scope)
            self.gsheet_client = gspread.authorize(creds)
        return self.gsheet_client

    @pf.run_async_in_thread  # to avoid customers have to wait to long
    @pf.exception_catch  # to stop raising exception
    @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER,to_emails=('vien@elsanow.io',
                                                                                               'hung.vu@elsanow.io'))
    @pf.create_exception_log_decorator(logger=logger,
                                       pre_message='Exception while working with gsheet',
                                       pos_message='TODO: manual re-run the above function')
    @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
    def post_to_rev_tracking(self, membership, voucher_list, customer_email,
                             formatted_date, discount_code, amt, discount_percent, device):
        client = self.get_gsheet_client()
        list_of_discount_codes = ['APPEN01', 'APPVI01', 'APPJA01', 'EMAVI01', 'EMAEN01', 'TELVI01', 'EMAENHO',
                                  'EMAENEM', 'EMAVIHO', 'EMAVIEM', 'EMAEND7', 'EMAVID7', 'EMAVIWE', 'EMAENWE']

        # change to these below on 01/2019
        rev_tracking_sheet = client.open_by_key('1j0hSvPRHqLvdb76iyFigcCEMQGHyS_tK4GsCRoAN0Gw').get_worksheet(0)
        month = rev_tracking_sheet.cell(2, 5, value_render_option='FORMULA').value
        gross_revenue = rev_tracking_sheet.cell(2, 9, value_render_option='FORMULA').value
        if device == '!iPhone':
            device = 'Android'
        else:
            device = 'iOS'

        for voucher in voucher_list:
            if discount_code in list_of_discount_codes:
                influencer = 'Internal campaigns'
            else:
                influencer = discount_code
            row = [membership, voucher, customer_email, formatted_date, month,
                   (discount_percent*.01), discount_code, amt, gross_revenue, device]
            rev_tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")

        if discount_code == 'INFKINYJA':
            sheet = client.open_by_key('1b20UK8Az-8HrDvT1TXeozHLd-LlBjAAQnKtJZhJyDME').sheet1
            month = sheet.cell(2, 5, value_render_option='FORMULA').value
            discount = sheet.cell(2, 6, value_render_option='FORMULA').value
            usd = sheet.cell(2, 7, value_render_option='FORMULA').value
            note = ""
            rev_share = sheet.cell(2, 9, value_render_option='FORMULA').value
            for voucher in voucher_list:
                row = [membership, voucher, customer_email, formatted_date, month, discount, usd, note, rev_share]
                sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")

        elif discount_code == 'INFSABA':
            sheet = client.open_by_key('1mxcRZc1XUlHv5d9U11w_KBKustc53QM5svxit8o_pVk').sheet1
            month = sheet.cell(2, 5, value_render_option='FORMULA').value
            discount = sheet.cell(2, 6, value_render_option='FORMULA').value
            usd = sheet.cell(2, 7, value_render_option='FORMULA').value
            note = ""
            rev_share = sheet.cell(2, 9, value_render_option='FORMULA').value
            for voucher in voucher_list:
                row = [membership, voucher, customer_email, formatted_date, month, discount, usd, note, rev_share]
                sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")

        elif discount_code == 'INFAYNIAU':
            sheet = client.open_by_key('1QRZq3dJ8BxVrBMOJxVC9wLLAswGMXRite2BOug6dHyo').sheet1
            month = sheet.cell(2, 6, value_render_option='FORMULA').value
            if(membership == 'lifetime_membership'):
                price = '90.26'
            elif(membership =='one_year_credit'):
                price = '43.00'
            for voucher in voucher_list:
                row = [membership, voucher, customer_email, formatted_date, price, month]
                sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")

        elif discount_code == 'BDVNDX': #Dreamplex
            sheet = client.open_by_key('1bVuL0Mpa-VTZ-o7RoXkBcxnQSshHHpDnwJHu3kcqRaQ').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            # row = [membership, code, formatted_date, price, discount, month]
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        elif discount_code == 'BDVNCLVS': #Dreamplex
            sheet = client.open_by_key('1wQ3S4MU0kQ_vNEYd451f6nPCUd4Y18KrVUjuBzjwBZQ').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            # row = [membership, code, formatted_date, price, discount, month]
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        elif discount_code == 'BDVNHANNAH': #Dreamplex
            sheet = client.open_by_key('1XSbFA0HysIgnoGAILj6GQvon8ML_ORJtDqgMMRAJREA').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            # row = [membership, code, formatted_date, price, discount, month]
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        elif discount_code == 'INFHOCLVN': #Dreamplex
            sheet = client.open_by_key('1RDO13mQGmk6w7HdMFqozNnJ-lgp6eE5OSROVjXXaY3I').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            # row = [membership, code, formatted_date, price, discount, month]
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        elif discount_code == 'INFLEKHVN': #Dreamplex
            sheet = client.open_by_key('1Y9kIC4_7X9Kiiqou3HKBB7Ki7A23KQp6SBw88zA4WUk').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            # row = [membership, code, formatted_date, price, discount, month]
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        elif discount_code == 'INFSINGEN': #Dreamplex
            sheet = client.open_by_key('1P_k9Yjxzem6mFnTG14c2TyO1AGA16VdFFrCcsvfriGk').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            # row = [membership, code, formatted_date, price, discount, month]
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        elif discount_code == 'INFHTAVN': #Dreamplex
            sheet = client.open_by_key('19C_6wyTt3yJ_jhCkQSdYortB3rcbAkklyauVqcTK5Ao').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            # row = [membership, code, formatted_date, price, discount, month]
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        elif discount_code == 'INFTHUYVN': #Dreamplex
            sheet = client.open_by_key('1KXAXNamYEuWk6jY96iuJl6y_9tXSXgliGgrBqACrBSk').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        elif discount_code == 'INFNTMDVN': #Dreamplex
            sheet = client.open_by_key('1EkQ-zRQn8kv9rjigLyBDOE_OIG4qKktpkDRqSIdZSnk').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        elif discount_code == 'INFHTVLVN': #Dreamplex
            sheet = client.open_by_key('1AigCqu0Y-7-RoawfwyNpNHdjWH4Vxrrd1JAy87Szw1s').sheet1
            now = datetime.datetime.now()
            month = now.strftime("%m")
            row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
            sheet.insert_row(row, index=2)

        else:
            try:
                influencer = Influencer.objects.get(discount_code=discount_code)
                sheet = client.open_by_key(influencer.gsheet_id).sheet1
                now = datetime.datetime.now()
                month = now.strftime("%m")
                row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
                sheet.insert_row(row, index=2)
            except Exception as e:
                logger.exception("Failed to post to gsheet for prefix %s, voucher %s, amt %s on %s" %(discount_code, voucher, amt, formatted_date))
        # need to test this flow 08/01/2019
        # influencer_rev_map = {
        #   'INFKINYJA': '1b20UK8Az-8HrDvT1TXeozHLd-LlBjAAQnKtJZhJyDME',
        #   'INFSABA': '1mxcRZc1XUlHv5d9U11w_KBKustc53QM5svxit8o_pVk',
        #   'INFAYNIAU': '1QRZq3dJ8BxVrBMOJxVC9wLLAswGMXRite2BOug6dHyo',
        #   'BDVNDX': '1bVuL0Mpa-VTZ-o7RoXkBcxnQSshHHpDnwJHu3kcqRaQ',
        #   'BDVNCLVS': '1wQ3S4MU0kQ_vNEYd451f6nPCUd4Y18KrVUjuBzjwBZQ',
        #   'BDVNHANNAH': '1XSbFA0HysIgnoGAILj6GQvon8ML_ORJtDqgMMRAJREA',
        #   'INFHOCLVN': '1RDO13mQGmk6w7HdMFqozNnJ-lgp6eE5OSROVjXXaY3I',
        #   'INFLEKHVN': '1Y9kIC4_7X9Kiiqou3HKBB7Ki7A23KQp6SBw88zA4WUk',
        #   'INFSINGEN': '1P_k9Yjxzem6mFnTG14c2TyO1AGA16VdFFrCcsvfriGk',
        #   'INFHTAVN': '19C_6wyTt3yJ_jhCkQSdYortB3rcbAkklyauVqcTK5Ao',
        #   'INFTHUYVN': '1KXAXNamYEuWk6jY96iuJl6y_9tXSXgliGgrBqACrBSk'
        # }
        #
        # for influencer, gsheet_code in influencer_rev_map.iteritems():
        #   if str(discount_code) == str(influencer):
        #       sheet = client.open_by_key(str(gsheet_code)).sheet1
        #       month = sheet.cell(2, 5, value_render_option='FORMULA').value
        #       discount = sheet.cell(2, 6, value_render_option='FORMULA').value
        #       usd = sheet.cell(2, 7, value_render_option='FORMULA').value
        #       note = ""
        #       rev_share = sheet.cell(2, 9, value_render_option='FORMULA').value
        #       for voucher in voucher_list:
        #           row = [membership, voucher, customer_email, formatted_date, month, discount, usd, note, rev_share]
        #           sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")

    @pf.run_async_in_thread  # to avoid customers have to wait to long
    @pf.exception_catch  # to stop raising exception
    @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER,to_emails=('vien@elsanow.io',
                                                                                               'hung.vu@elsanow.io'))
    @pf.create_exception_log_decorator(logger=logger,
                                       pre_message='Exception while working with gsheet',
                                       pos_message='TODO: manual re-run the above function')
    @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
    def post_to_gsheet(self, tx, discount_percent, voucher_list, customer_email,
                       discount_code, membership, amt='', formatted_date=''):
        client = self.get_gsheet_client()

        sheet = client.open('Automated Voucher Record').sheet1
        month = sheet.cell(2, 8, value_render_option='FORMULA').value
        for voucher in voucher_list:
            row = [tx, membership, discount_percent, discount_code, voucher, customer_email, formatted_date, month, "", amt]
            sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


@log_cookie_all_view_function
class BaseLeadView(BaseView):
    get_template = 'vn/pay_now_payment_GET.html'
    post_template = 'vn/pay_now_payment_POST.html'
    paypal_ID = '2PJCQ3AV6RLFA'
    add_payoo_param = True

    def generate_payoo_params(self, *args, **kwargs):
        if self.add_payoo_param:
            return generate_payoo_params(*args, **kwargs)
        else:
            return {}

    def handle_registration_form(self, request):
        email = request.POST.get('email', '')
        membership = request.POST.get('membership', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        memberships = request.POST.get('memberships', '')
        lead_source = request.POST.get('lead_source', '')
        facebook_adset = request.POST.get('facebook_adset', '')
        discount_code = self.get_discount_code(request)
        gclid_field = request.POST.get('gclid_field', '')

        utm_source = request.POST.get('source', '')
        utm_campaign = request.POST.get('campaign', '')
        utm_content = request.POST.get('content', '')
        utm_term = request.POST.get('term', '')

        if self.check_phone_submit(phone, lead_source):
            return HttpResponseRedirect('/')

        # save lead to database
        lead = self.create_lead_database(name, phone, email, lead_source, membership,
                    facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field)
        try:
            crm_id = self.create_lead_crm(name, phone, email, lead_source, membership,
                        facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field)
            lead.CRMID = crm_id
            try:
                lead.save()
            except:
                pass
        except:
            logger.exception('Add new lead to crm fail')
            crm_id = uuid.uuid4()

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
                          **self.extra_params(request)
                      })

    def extra_params(self, request):
        return {}

    def get(self, request):
        try:
            payment_method = self.update(request)
            return render(request, self.get_template, {"submitted_msg": "Done", "payment_method": payment_method})
        except:
            return HttpResponseRedirect('/')

    def post(self, request):
        return self.handle_registration_form(request)
