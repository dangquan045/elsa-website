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
reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')


class BasePaymentView(View):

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
