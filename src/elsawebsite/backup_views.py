from influencers.models import Influencer
import boto3
import botocore
import datetime
import json
import logging
import gspread
import math
import mistune
import os
import requests
import sys
import urllib
import random
import hashlib
import base64
import xmltodict
import hmac
import uuid
import re
# from urllib.parse import unquote

from boto3.dynamodb.conditions import Key, Attr
from oauth2client.service_account import ServiceAccountCredentials
from django.utils import timezone
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from django.core.mail import EmailMultiAlternatives
from django.core.mail import send_mail
from django.shortcuts import (redirect, render)
from django.template.loader import get_template
from django.template import Context
from django.views.generic import TemplateView
from django.views import View
from django.http import (HttpResponse, HttpResponseRedirect, HttpResponseNotFound)
from django.utils import translation
from .payment import (send_to_fpt, send_email, post_to_gsheet, convert_lead_to_deal,
					  get_deal_from_deal_zoho, get_info_from_contact_zoho, update_payment_deal_on_zoho)
reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')


def _getIP(request):
	x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
	# logger.debug("x_forwarded_for", x_forwarded_for)
	if x_forwarded_for:
		ip = x_forwarded_for.split(',')[0]
	else:
		try:
			ip = request.META.get('REMOTE_ADDR')
		except Exception as e:
			logger.debug("get remote_addr failed: ", e)
			return('US')
	if ip == '127.0.0.1':
		return('VN')
	else:
		try:
			response = reader.country(ip)
			return(response['country_code'])
		except Exception as e:
			logger.debug("reading country IP failed: ", e)
			return('US')

def _getIPSum(request):
	x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
	if x_forwarded_for:
		ip = x_forwarded_for.split(',')[0]
	else:
		try:
			ip = request.META.get('REMOTE_ADDR')
		except Exception as e:
			logger.debug("get remote_addr failed: ", e)
			return('US')
	ip_digits = ip.split('.')
	sum = 0
	for i in ip_digits:
		sum += int(i)
	return sum


def _set_vi_language(request):
	try:
		if request.session[translation.LANGUAGE_SESSION_KEY]:
			is_set_session_lang = True
	except Exception as e:
		is_set_session_lang = False
	user_language = request.LANGUAGE_CODE

	if not is_set_session_lang:
		country = _getIP(request)
		if country == 'VN':
			user_language = 'vi'
		elif country == 'JP':
			user_language = 'ja'
		else:
			user_language = 'en'
	translation.activate(user_language)
	request.session[translation.LANGUAGE_SESSION_KEY] = user_language


def _facebookIds():
	facebook_ids = [100008323924434, 100005908800395, 100004280800176,
					100022093450858, 100020255105112, 100008096014534,
					100004996901005, 100010559449021, 100006702398079,
					100011655035871, 100014677876531, 100008961349328
					]
	return facebook_ids


def get_device(request):
    user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
    if "iphone" in user_agent.lower():
        return "iPhone"
    else:
        return "!iPhone"


class BogoSpecial(View):

	def get_discount_percent(self, membership, amt):
		if(membership == 'lifetime_membership'):
			return math.floor((1 - (amt / 400))*100)
		elif(membership == 'three_months_credit'):
			return math.floor((1 - (amt / 9))*100)
		elif(membership == 'six_months_credit'):
			return math.floor((1 - (amt / 18))*100)
		elif(membership == 'one_year_credit'):
			return math.floor((1 - (amt / 30))*100)
		elif(membership == 'one_month_credit'):
			return math.floor((1 - (amt / 4))*100)

	def check_voucher_created(self, tx):
		table = self.get_dynamodb_table()
		response = table.query(
			KeyConditionExpression=Key('Transaction_ID').eq(tx)
		)
		if response['Count'] == 0:
			return False
		return True

	def get_dynamodb_table(self):
		dynamodb = boto3.resource(
			'dynamodb',
			aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
			aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
			region_name=settings.REGION_NAME
		)
		return dynamodb.Table(settings.TABLE_NAME)

	def get_session_token(self):
		LOGIN_URL = settings.VOUCHER_LOGIN_URL
		TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN}
		body = {"email":"voucher@elsanow.io","password":"vienvien2elsa"}
		response = requests.post(LOGIN_URL, headers=headers, json=body, verify=False)
		logger.debug("Body: ", body)
		logger.debug("Headers: ", headers)
		logger.debug("Response: ", response.status_code)
		if response.status_code == 200:
			session_token = json.loads(response.text)['session']
			return session_token

	def get_voucher(self, session_token, voucher_json):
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

	def send_email(self, name, to_email, voucher_list, discount_code, country):
		if(country == 'VN'):
			plaintext = get_template('emails/voucher-vn.txt')
			htmly = get_template('emails/voucher-vn.html')
		elif(country == 'JP'):
			plaintext = get_template('emails/voucher-jp.txt')
			htmly = get_template('emails/voucher-jp.html')
		else:
			plaintext = get_template('emails/voucher-en.txt')
			htmly = get_template('emails/voucher-en.html')
		d = { 'name': name, 'voucher_list': voucher_list, 'discount_code':discount_code, 'customer_email': to_email}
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

	def post_to_gsheet(self, tx, discount_percent, voucher_list, customer_email, discount_code, membership):
		DIRNAME = os.path.dirname(__file__)
		scope = ['https://spreadsheets.google.com/feeds','https://www.googleapis.com/auth/drive']
		creds = ServiceAccountCredentials.from_json_keyfile_name(os.path.join(DIRNAME, 'client_secret.json'), scope)
		client = gspread.authorize(creds)
		now = datetime.datetime.now()
		formatted_date = now.strftime("%Y-%m-%d %H:%M")

		sheet = client.open('Automated Voucher Record').sheet1
		for voucher in voucher_list:
			row = [tx, membership, discount_percent, discount_code, voucher, customer_email, formatted_date, "Yes"]
			sheet.insert_row(row, 2)

	def get_voucher_list(self, tx):
		voucher_list = []
		table = self.get_dynamodb_table()
		response = table.query(
			KeyConditionExpression=Key('Transaction_ID').eq(tx)
		)
		logger.debug("Dynamo DB Query response", response)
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

	def get(self, request):
		country = _getIP(request)
		if(country == 'VN'):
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

		#split response line by line
		fields = paypal_response.text.split('\n')

		logger.debug("paypal_response status code", paypal_response.status_code)
		transaction_status = fields[0]
		logger.debug("Get Transaction Status", transaction_status)

		if(transaction_status == 'SUCCESS'):
			#convert response string to dict to extract fields
			transaction_fields = dict()
			for field in fields[1:(len(fields)-1)]:
				details = field.split('=')
				logger.debug("details", details)
				transaction_fields[details[0]] = details[1]
			logger.debug("transaction_fields", transaction_fields)
			# logger.debug("transaction_fields", transaction_fields)

			#extract transaction fields
			#extract transaction fields
			amt = float(transaction_fields['mc_gross'])
			if (amt == 79.99 or amt == 64):
				membership = 'lifetime_membership'
			elif (amt == 23.99  or amt == 26.99 or amt == 29.99 or amt == 43.00 or amt == 52.99 or amt == 55.99 or amt == 59.99):
				membership = 'one_year_credit'
			elif (amt == 17.52):
				membership = 'six_months_credit'
			elif (amt == 8.99):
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
			if ( str(membership) == 'lifetime_membership' or str(membership) == 'one_year_credit'):
				logger.debug("membership lifetime or one year", membership)
				if(str(membership) == 'lifetime_membership'):
					prefix = str(discount_code) + "3MONTH"
					voucher_json_2 = self.get_voucher_json("three_months_credit", 1, .01, prefix, 0)
				elif(str(membership) == 'one_year_credit'):
					prefix = str(discount_code) + "1MONTH"
					voucher_json_2 = self.get_voucher_json("one_month_credit", 1, .01, prefix, 0)
				if voucher_created == False:
					session_token = self.get_session_token()
					voucher_list_1 = self.get_voucher(session_token, voucher_json_1)
					voucher_list_2 = self.get_voucher(session_token, voucher_json_2)
					voucher_list = voucher_list_1 + voucher_list_2
					self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))
					self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))
					self.send_email(name, customer_email, voucher_list, discount_code, country)
					return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
				else:
					voucher_list = self.get_voucher_list(tx)
					return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
			else:
				logger.debug("membership 6month or 3 month", membership)
				if voucher_created == False:
					session_token = self.get_session_token()
					voucher_list = self.get_voucher(session_token, voucher_json_1)
					self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))
					self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))
					self.send_email(name, customer_email, voucher_list, discount_code, country)
					return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
				else:
					voucher_list = self.get_voucher_list(tx)
					return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
		else:
			return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})


class PayPal(View):

	def get_discount_percent(self, membership, amt):
		if(membership == 'lifetime_membership'):
			if(amt == 90.26):
				full_price = 452
			elif(amt == 98.99):
				full_price = 494.99
			elif(amt == 85.81):
				return 79
			else:
				full_price = 400
			return math.ceil((1 - (amt / full_price))*100)
		elif(membership == 'three_months_credit'):
			if (amt == 11.49):
				return 10
			elif (amt == 9.99):
				return 20
			else:
				return 0
		elif(membership == 'six_months_credit'):
			if (amt == 18.99):
				return 10
			elif (amt == 16.99):
				return 20
			else:
				return 0
		elif(membership == 'one_year_credit'):
			if(amt == 34.35):
				return math.floor((1 - (amt / 43))*100)
			elif(amt == 43):
				return math.floor((1 - (amt / 54))*100)
			elif(amt == 52.99):
				return math.floor((1 - (amt / 65))*100)
			elif(amt == 59.99 or amt == 55.99):
				return math.floor((1 - (amt / 75))*100)
			elif(amt == 29.99):
				return 28
			elif(amt == 38.56):
				return 15
			return math.floor((1 - (amt / 30))*100)
		elif(membership == 'one_month_credit'):
			return math.floor((1 - (amt / 4))*100)

	def check_voucher_created(self, tx):
		table = self.get_dynamodb_table()
		response = table.query(
			KeyConditionExpression=Key('Transaction_ID').eq(tx)
		)
		if response['Count'] == 0:
			return False
		return True

	def get_dynamodb_table(self):
		dynamodb = boto3.resource(
			'dynamodb',
			aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
			aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
			region_name=settings.REGION_NAME
		)
		return dynamodb.Table(settings.TABLE_NAME)

	def get_session_token(self):
		LOGIN_URL = settings.VOUCHER_LOGIN_URL
		TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN}
		body = {"email":"voucher@elsanow.io","password":"vienvien2elsa"}
		try:
			response = requests.post(LOGIN_URL, headers=headers, json=body, verify=False)
		except:
			logger.debug("Body: ", body)
			logger.debug("Headers: ", headers)
			logger.debug("Response: ", response.status_code)
		if response.status_code == 200:
			session_token = json.loads(response.text)['session']
			return session_token

	def get_voucher(self, session_token, voucher_json):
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

	def send_email(self, name, to_email, voucher_list, discount_code, country):
		if(country == 'VN'):
			plaintext = get_template('emails/voucher-vn.txt')
			htmly = get_template('emails/voucher-vn.html')
		elif(country == 'JP'):
			plaintext = get_template('emails/voucher-jp.txt')
			htmly = get_template('emails/voucher-jp.html')
		else:
			plaintext = get_template('emails/voucher-en.txt')
			htmly = get_template('emails/voucher-en.html')
		d = { 'name': name, 'voucher_list': voucher_list, 'discount_code':discount_code, 'customer_email': to_email}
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

	def post_to_rev_tracking(self, client, membership, voucher_list, customer_email, formatted_date, discount_code, amt, discount_percent, device):
		list_of_discount_codes = ['APPEN01', 'APPVI01', 'APPJA01', 'EMAVI01', 'EMAEN01', 'TELVI01', 'EMAENHO', 'EMAENEM', 'EMAVIHO', 'EMAVIEM', 'EMAEND7', 'EMAVID7', 'EMAVIWE', 'EMAENWE']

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
			row = [membership, voucher, customer_email, formatted_date, month, (discount_percent*.01), discount_code, amt, gross_revenue, device]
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
		# 	'INFKINYJA': '1b20UK8Az-8HrDvT1TXeozHLd-LlBjAAQnKtJZhJyDME',
		# 	'INFSABA': '1mxcRZc1XUlHv5d9U11w_KBKustc53QM5svxit8o_pVk',
		# 	'INFAYNIAU': '1QRZq3dJ8BxVrBMOJxVC9wLLAswGMXRite2BOug6dHyo',
		# 	'BDVNDX': '1bVuL0Mpa-VTZ-o7RoXkBcxnQSshHHpDnwJHu3kcqRaQ',
		# 	'BDVNCLVS': '1wQ3S4MU0kQ_vNEYd451f6nPCUd4Y18KrVUjuBzjwBZQ',
		# 	'BDVNHANNAH': '1XSbFA0HysIgnoGAILj6GQvon8ML_ORJtDqgMMRAJREA',
		# 	'INFHOCLVN': '1RDO13mQGmk6w7HdMFqozNnJ-lgp6eE5OSROVjXXaY3I',
		# 	'INFLEKHVN': '1Y9kIC4_7X9Kiiqou3HKBB7Ki7A23KQp6SBw88zA4WUk',
		# 	'INFSINGEN': '1P_k9Yjxzem6mFnTG14c2TyO1AGA16VdFFrCcsvfriGk',
		# 	'INFHTAVN': '19C_6wyTt3yJ_jhCkQSdYortB3rcbAkklyauVqcTK5Ao',
		# 	'INFTHUYVN': '1KXAXNamYEuWk6jY96iuJl6y_9tXSXgliGgrBqACrBSk'
		# }
		#
		# for influencer, gsheet_code in influencer_rev_map.iteritems():
		# 	if str(discount_code) == str(influencer):
		# 		sheet = client.open_by_key(str(gsheet_code)).sheet1
		# 		month = sheet.cell(2, 5, value_render_option='FORMULA').value
		# 		discount = sheet.cell(2, 6, value_render_option='FORMULA').value
		# 		usd = sheet.cell(2, 7, value_render_option='FORMULA').value
		# 		note = ""
		# 		rev_share = sheet.cell(2, 9, value_render_option='FORMULA').value
		# 		for voucher in voucher_list:
		# 			row = [membership, voucher, customer_email, formatted_date, month, discount, usd, note, rev_share]
		# 			sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")

	def post_to_gsheet(self, tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt, device):
		DIRNAME = os.path.dirname(__file__)
		scope = ['https://spreadsheets.google.com/feeds','https://www.googleapis.com/auth/drive']
		creds = ServiceAccountCredentials.from_json_keyfile_name(os.path.join(DIRNAME, 'client_secret.json'), scope)
		client = gspread.authorize(creds)
		now = datetime.datetime.now()
		formatted_date = now.strftime("%Y-%m-%d")
		try:
			self.post_to_rev_tracking(client, membership, voucher_list, customer_email, formatted_date, discount_code, amt, discount_percent, device)
		except Exception as e:
			logger.debug("Post to g sheet Error: ", e)
			logger.debug("post_to_rev_tracking failed: ", [membership, voucher_list, customer_email, formatted_date, discount_code])
		sheet = client.open('Automated Voucher Record').sheet1
		month = sheet.cell(2, 8, value_render_option='FORMULA').value
		for voucher in voucher_list:
			row = [tx, membership, discount_percent, discount_code, voucher, customer_email, formatted_date, month, "", amt]
			sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")

	def get_voucher_list(self, tx):
		voucher_list = []
		table = self.get_dynamodb_table()
		response = table.query(
			KeyConditionExpression=Key('Transaction_ID').eq(tx)
		)
		for i in range (0, response['Count']):
			voucher_list.append(response['Items'][0]['voucher'])
		return voucher_list

	def get(self, request):
		try:
			device = get_device(request)
			logger.debug("device: ", device)
		except Exception as e:
			logger.debug("get device failed")
			device = "Unknown"
		try:
			country = _getIP(request)
			if(country == 'VN'):
				page_template = 'pages/paypal-vn.html'
			elif(country == 'JP'):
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

		if(transaction_status == 'SUCCESS'):
			#convert response string to dict to extract fields
			logger.info('Payment by Paypal success, country %s' % country)
			transaction_fields = dict()
			for field in fields[1:(len(fields)-1)]:
				details = field.split('=')
				logger.debug("details", details)
				transaction_fields[details[0]] = details[1]

			#extract transaction fields
			amt = float(transaction_fields['mc_gross'])
			if (amt == 79.99 or amt == 98.99 or amt == 64 or
				amt == 90.26 or amt == 122.00 or amt == 72.00 or
				amt == 75.99 or amt == 85.81 or amt == 99.99 or amt == 2973):
				membership = 'lifetime_membership'
			elif (amt == 23.99  or amt == 26.99 or amt == 29.99 or
				amt == 43.00 or amt == 52.99 or amt == 34.35 or
				amt == 59.99 or amt == 38.56 or amt == 55.99 or amt == 53.02 or
				  amt == 1599 or amt == 1399 or amt == 1439 or amt == 1289):  # 1599 THB
				membership = 'one_year_credit'
			elif (amt == 17.52 or amt == 16.19 or amt == 17.99 or
				amt == 21.34 or amt == 18.99 or amt == 16.99):
				membership = 'six_months_credit'
			elif (amt == 8.99 or amt == 8.09 or amt == 12.46 or
				amt == 11.49 or amt == 9.99 or amt == 17.21 or amt == 519 or amt == 439 or amt == 389): #519 THB
				membership = 'three_months_credit'
			elif (amt == 199 or amt == 169 or amt == 149): # 199THB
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
			if(customer_country == 'VN'):
				page_template = 'pages/paypal-vn.html'
			elif(customer_country == 'JP'):
				page_template = 'pages/paypal-jp.html'
			else:
				page_template = 'pages/paypal.html'
			logger.debug("residence_country: ", customer_country, page_template)

			quantity = transaction_fields['quantity']
			discount_percent = self.get_discount_percent(str(membership), float(amt))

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
			if voucher_created == False:
				session_token = self.get_session_token()
				voucher_list = self.get_voucher(session_token, voucher_json)
				self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code), str(membership), amt, device)
				self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))
				self.send_email(name, customer_email, voucher_list, discount_code, customer_country)
				return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
			else:
				voucher_list = self.get_voucher_list(tx)
				return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
		else:
			return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})


class Payoo(View):


	def get_discount_percent(self, membership, amt):
		if(membership == 'lifetime_membership'):
			return 78.47
		elif(membership == 'one_year_credit'):
			return 12.65
		elif (membership == 'six_months_credit'):
			return 10
		elif (membership == 'three_months_credit'):
			return 0
		elif (membership == 'one_month_credit'):
			return 0

	def check_voucher_created(self, tx):
		table = self.get_dynamodb_table()
		response = table.query(
			KeyConditionExpression=Key('Transaction_ID').eq(tx)
		)
		if response['Count'] == 0:
			return False
		return True

	def get_dynamodb_table(self):
		dynamodb = boto3.resource(
			'dynamodb',
			aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
			aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
			region_name=settings.REGION_NAME
		)
		return dynamodb.Table(settings.TABLE_NAME)

	def get_session_token(self):
		LOGIN_URL = settings.VOUCHER_LOGIN_URL
		TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN}
		body = {"email":"voucher@elsanow.io","password":"vienvien2elsa"}
		try:
			response = requests.post(LOGIN_URL, headers=headers, json=body, verify=False)
		except:
			logger.debug("Body: ", body)
			logger.debug("Headers: ", headers)
			logger.debug("Response: ", response.status_code)
		if response.status_code == 200:
			session_token = json.loads(response.text)['session']
			return session_token

	def get_voucher(self, session_token, voucher_json):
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


	def convert_amount_to_usd(self, amount):
		usd_amount = int(amount) / 23250
		return round(usd_amount, 2)


	def get(self, request):
		try:
			device = get_device(request)
			logger.debug("device: ", device)
		except Exception as e:
			logger.debug("get device failed")
			device = "Unknown"
		try:
			country = _getIP(request)
			if(country == 'VN'):
				page_template = 'pages/payment/new-vn.html'
			elif(country == 'JP'):
				page_template = 'pages/payment/new-jp.html'
			else:
				page_template = 'pages/payment/new-en.html'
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
		string_check = '%s%s.%s.%s'%(payoo_key, session, order_no, transaction_status)
		payoo_checksum = hashlib.sha512(string_check.encode()).hexdigest()

		if checksum != payoo_checksum:
			return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})

		session = base64.b64decode(session).decode('utf-8')

		try:
			voucher_created = self.check_voucher_created(tx)
		except Exception as e:
			logger.debug("Voucher created failed: ", e)
			logger.debug("Current Transaction ID", tx)

		if(transaction_status == '1'):
			vnd_amount = totalAmount
			totalAmount = self.convert_amount_to_usd(totalAmount)

			fields = session.split('__')
			quantity = 1
			membership = fields[0]
			phone = fields[1]
			name = fields[2]
			customer_email = fields[2]
			discount_code = fields[3]
			type = fields[4]
			customer_country = 'VN'

			if(customer_country == 'VN'):
				page_template = 'pages/payment/new-vn.html'
			elif(customer_country == 'JP'):
				page_template = 'pages/payment/new-jp.html'
			else:
				page_template = 'pages/payment/new-en.html'
			logger.debug("residence_country: ", customer_country, page_template)

			while True:
				try:
					voucher_created = self.check_voucher_created(orderId)
				except Exception as e:
					voucher_created = False
				if voucher_created:
					break

			voucher_list = self.get_voucher_list(tx)
			return render(request, page_template,
						  {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
						   'discount_code': discount_code})
		else:
			return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})


class PayooNotify(View):

	def get_discount_percent(self, membership, amt):
		if (membership == 'lifetime_membership'):
			return 78.47
		elif (membership == 'one_year_credit'):
			return 12.65
		elif (membership == 'six_months_credit'):
			return 10
		elif (membership == 'three_months_credit'):
			return 0
		elif (membership == 'one_month_credit'):
			return 0

	def check_voucher_created(self, tx):
		table = self.get_dynamodb_table()
		response = table.query(
			KeyConditionExpression=Key('Transaction_ID').eq(tx)
		)
		if response['Count'] == 0:
			return False
		return True

	def get_dynamodb_table(self):
		dynamodb = boto3.resource(
			'dynamodb',
			aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
			aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
			region_name=settings.REGION_NAME
		)
		return dynamodb.Table(settings.TABLE_NAME)

	def get_session_token(self):
		LOGIN_URL = settings.VOUCHER_LOGIN_URL
		TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN}
		body = {"email":"voucher@elsanow.io","password":"vienvien2elsa"}
		try:
			response = requests.post(LOGIN_URL, headers=headers, json=body, verify=False)
		except:
			logger.debug("Body: ", body)
			logger.debug("Headers: ", headers)
			logger.debug("Response: ", response.status_code)
		if response.status_code == 200:
			session_token = json.loads(response.text)['session']
			return session_token

	def get_voucher(self, session_token, voucher_json):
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

	def convert_amount_to_usd(self, amount):
		usd_amount = int(amount) / 23250
		return round(usd_amount, 2)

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
				totalAmount = self.convert_amount_to_usd(totalAmount)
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
					"price": float(totalAmount)
				}

				if voucher_created == False:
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
			if(country == 'VN'):
				page_template = 'pages/paypal-vn.html'
			elif(country == 'JP'):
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
		string_check = '%s%s.%s.%s'%(payoo_key, session, order_no, transaction_status)
		payoo_checksum = hashlib.sha512(string_check.encode()).hexdigest()

		if checksum != payoo_checksum:
			return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})

		session = base64.b64decode(session).decode('utf-8')

		try:
			voucher_created = self.check_voucher_created(tx)
		except Exception as e:
			logger.debug("Voucher created failed: ", e)
			logger.debug("Current Transaction ID", tx)

		if(transaction_status == '1'):
			vnd_amount = totalAmount
			totalAmount = self.convert_amount_to_usd(totalAmount)
			fields = session.split('__')
			quantity = 1
			membership = fields[0]
			phone = fields[1]
			name = fields[2]
			customer_email = fields[2]
			discount_code = fields[3]
			type = fields[4]
			customer_country = 'VN'

			if(customer_country == 'VN'):
				page_template = 'pages/paypal-vn.html'
			elif(customer_country == 'JP'):
				page_template = 'pages/paypal-jp.html'
			else:
				page_template = 'pages/paypal.html'
			logger.debug("residence_country: ", customer_country, page_template)

			quantity = 1
			discount_percent = self.get_discount_percent(str(membership), float(totalAmount))
			discount_code = '%sPA' % discount_code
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
				"price": float(totalAmount)
			}


			if voucher_created == False:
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
				return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
			else:
				voucher_list = self.get_voucher_list(tx)
				return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
		else:
			return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})


class AjaxPayment(View):

	def post(self, request):
		logger.debug("hit ajax payment")
		try:
			OAUTH_TOKEN = _getToken()
		except Exception as e:
			logger.exception(e)
			OAUTH_TOKEN = _refreshToken()
		try:
			# request.session["access_token"] = Payment.get_zoho_token()
			email = request.POST.get('email')
			membership = request.POST.get('membership')
			name = request.POST.get('name')
			phone = request.POST.get('phone')
			facebook_adset = request.POST.get('facebook_adset')
			utm_source = request.POST.get('source')
			utm_campaign = request.POST.get('campaign')
			utm_content = request.POST.get('content')
			utm_term = request.POST.get('term')
			discount_code = request.POST.get('discount_code')
			logger.debug("discount_code: ", discount_code)
			logger.debug("source: ", utm_source)
		except Exception as e:
			logger.debug("error error", e)
			logger.debug("Get Post params failed: ", e)
		try:
			lead = Leads(
				email=email, name=name, phone=phone,
				membership=membership, lead_source=discount_code,
				utm_source=utm_source, facebook_adset=facebook_adset,
				utm_campaign=utm_campaign, utm_content=utm_content,
				utm_term=utm_term
			)
			lead.save()
		except Exception as e:
			logger.exception(e)

		url = "https://www.zohoapis.com/crm/v2/Leads"

		headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
		data = {
			"data": [
			{
				"Last_Name": name,
				"Phone": phone,
				"Email": email,
				"Lead_Source": discount_code,
				"Package" : membership,
				"FB_AD_SET": facebook_adset,
				"UTM_Source": utm_source,
				"UTM_Campaign": utm_campaign,
				"UTM_Content": utm_content,
				"UTM_Term": utm_term,
			}
			]
		}

		try:
			response = requests.post(url, json=data, headers=headers)
			json_data = json.loads(response.text)["data"][0]
			id = json_data['details']['id']
			lead.CRMID = id
			lead.save()
			return HttpResponse(json.dumps({'record_id' : id}), content_type='application/json')
		except Exception as e:
			logger.exception(e)
			return HttpResponse(json.dumps({'record_id' : ''}), content_type='application/json')

class MomoReturn(View):

	def get_discount_percent(self, membership, amt):
		if (membership == 'lifetime_membership'):
			return 78.47
		elif (membership == 'one_year_credit'):
			return 12.65
		elif (membership == 'six_months_credit'):
			return 10
		elif (membership == 'three_months_credit'):
			return 0
		elif (membership == 'one_month_credit'):
			return 0

	def check_voucher_created(self, tx):
		table = self.get_dynamodb_table()
		response = table.query(
			KeyConditionExpression=Key('Transaction_ID').eq(tx)
		)
		if response['Count'] == 0:
			return False
		return True

	def get_dynamodb_table(self):
		dynamodb = boto3.resource(
			'dynamodb',
			aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
			aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
			region_name=settings.REGION_NAME
		)
		return dynamodb.Table(settings.TABLE_NAME)

	def get_session_token(self):
		LOGIN_URL = settings.VOUCHER_LOGIN_URL
		TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN}
		body = {"email":"voucher@elsanow.io","password":"vienvien2elsa"}
		try:
			response = requests.post(LOGIN_URL, headers=headers, json=body, verify=False)
		except:
			logger.debug("Body: ", body)
			logger.debug("Headers: ", headers)
			logger.debug("Response: ", response.status_code)
		if response.status_code == 200:
			session_token = json.loads(response.text)['session']
			return session_token

	def get_voucher(self, session_token, voucher_json):
		VOUCHER_URL = settings.VOUCHER_CREATION_URL
		TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN, "x-session-token": session_token}
		body = voucher_json

		try:
			response = requests.post(VOUCHER_URL, headers=headers, json=body, verify=False)
			obj = json.loads(response.text)
			return obj["vouchers"]
		except:
			logger.error('cant get voucher from server')
			raise Exception('[500] Internal Server Error. Please contact support@elsanow.io')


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


	def convert_amount_to_usd(self, amount):
		usd_amount = int(amount) / 23250
		return round(usd_amount, 2)

	def post(self, request):
		try:
			device = get_device(request)
			logger.debug("device: ", device)
		except Exception as e:
			logger.debug("get device failed")
			device = "Unknown"
		try:
			country = _getIP(request)
			if(country == 'VN'):
				page_template = 'pages/payment/new-vn.html'
			elif(country == 'JP'):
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
					   + "&localMessage=" + localMessage + "&responseTime=" + responseTime\
					   + "&errorCode=" + errorCode + "&payType=" + payType + "&extraData=" + extraData

		logger.info('Body momo return {}'.format(rawSignature))
		h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
		check_signature = h.hexdigest()

		if signature != check_signature:
			return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})

		session = base64.b64decode(requestId).decode('utf-8')

		if(errorCode == '0'):
			vnd_amount = amount
			amount = self.convert_amount_to_usd(amount)
			fields = session.split('__')
			quantity = 1
			membership = fields[0]
			phone = fields[1]
			name = extraData
			customer_email = fields[2]
			discount_code = fields[3]
			type = fields[4]

			if(country == 'VN'):
				page_template = 'pages/payment/new-vn.html'
			elif(country == 'JP'):
				page_template = 'pages/payment/new-jp.html'
			else:
				page_template ='pages/payment/new-en.html'
			logger.debug("residence_country: ", country, page_template)

			quantity = 1
			discount_percent = self.get_discount_percent(str(membership), float(amount))
			discount_code = '%sMO' % discount_code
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
				"price": float(amount)
			}
			try:
				voucher_created = self.check_voucher_created(orderId)
			except Exception as e:
				logger.debug("Voucher created failed: ", e)
				logger.debug("Current Transaction ID", orderId)


			if voucher_created == False:
				logger.info('Payment %s by Momo success' %type)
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

				return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
			else:
				voucher_list = self.get_voucher_list(orderId)
				return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
		else:
			logger.info('Payment by Momo unsuccess')
			return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})

	def get(self, request):
		try:
			device = get_device(request)
			logger.debug("device: ", device)
		except Exception as e:
			logger.debug("get device failed")
			device = "Unknown"
		try:
			country = _getIP(request)
			if(country == 'VN'):
				page_template = 'pages/payment/new-vn.html'
			elif(country == 'JP'):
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
					   + "&localMessage=" + localMessage + "&responseTime=" + responseTime\
					   + "&errorCode=" + errorCode + "&payType=" + payType + "&extraData=" + extraData
		h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
		check_signature = h.hexdigest()
		if signature != check_signature:
			return render(request, 'pages/paypal-vn.html', {"error_message": "Your payment did not go through. Please try again"})

		session = base64.b64decode(requestId).decode('utf-8')

		if errorCode == '0':
			fields = session.split('__')
			name = extraData
			customer_email = fields[2]
			discount_code = fields[3]
			type = fields[4]

			if(country == 'VN'):
				page_template = 'pages/payment/new-vn.html'
			elif(country == 'JP'):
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
			return render(request, 'pages/paypal-vn.html', {"error_message": "Your payment did not go through. Please try again"})


import datetime
import json
import logging
import requests
import urllib
import hashlib
import uuid
import base64
import re
from django.views import View
from django.shortcuts import (redirect, render)
from django.http import (HttpResponse, HttpResponseRedirect, JsonResponse)

from django.utils import timezone
from django.conf import settings
from zohoelsa.models import Leads
from discount.models import DiscountCode, BadDiscountReducePercent, BadDiscountReduceAmount
from .baseviews import BaseLeadView
from elsawebsite.utils import (
    get_zoho_token
)
from helper import profile as pf


class TestLog:
    def info(self, msg):
        print(msg)


logger = logging.getLogger('logdna')
log_cookie_all_view_function = pf.create_log_cookie_decorator_for_class(logger=logger,
                                                                        pre_message='Visiting cookie log on pre-payment view',
                                                                        pos_message='Useful for tracking user')


@log_cookie_all_view_function
class NewPayment(View):
    get_template = 'vn/pay_now_payment_GET.html'
    post_template = 'vn/pay_now_payment_POST.html'

    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            logger.info("REQUEST ACCESS TOKEN RESPONSE: ", json.loads(response.text))
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
            logger.info("OAUTH_TOKEN: %s" % OAUTH_TOKEN)
        except Exception as e:
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
            logger.error("Failed to get OAUTH_TOKEN. Getting token from session. Error: %s. OAUTH_TOKEN: %s" % (
                e, OAUTH_TOKEN))

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')
        logger.info("Record_id: {}, Street: {}, data: {}, payment_method: {}".format(
            record_id, street, date, payment_method))
        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error("Failed saving lead: %s" % error)

        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            logger.info("Zoho update info. Url: {}. Data: {}. headers: {}. response.text: {}".format(
                url, data, headers, response.text))
            return render(request, self.get_template, {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error("Failed updating zoho: %s" % e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no,
                             lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD' % (membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                        '<name>' + name + '</name>' \
                                          '<phone>' + phone + '</phone>' \
                                                              '<address></address>' \
                                                              '<email>' + email + '</email>' \
                                                                                  '</customer>'

        xml_order = '<shops>' \
                    '<shop>' \
                    '<username>' + settings.PAYOO_USERNAME + '</username>' \
                                                             '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                                                                                                    '<session>' + session.decode(
            "utf-8") + '</session>' \
                       '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                                                              '<shop_domain>https://elsaspeak.com</shop_domain>' \
                                                              '<shop_back_url>' + shop_back_url + '</shop_back_url>' \
                                                                                                  '<order_no>' + str(
            order_no) + '</order_no>' \
                        '<order_cash_amount>' + amount_order + '</order_cash_amount>' \
                                                               '<order_ship_date>' + order_ship_date + '</order_ship_date>' \
                                                                                                       '<order_ship_days>0</order_ship_days>' \
                                                                                                       '<order_description>' + order_description + '</order_description>' \
                                                                                                                                                   '<notify_url>' + notify_url + '</notify_url>' \
                                                                                                                                                                                 '<validity_time>' + validity_time + '</validity_time>' \
                    + customer_info + \
                    '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    def get_amount(self, membership):
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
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

    def post(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
            logger.info("OAUTH_TOKEN: %s" % OAUTH_TOKEN)
        except Exception as e:
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
            logger.error("Failed to get OAUTH_TOKEN. Getting token from session. Error: %s. OAUTH_TOKEN: %s" % (
                e, OAUTH_TOKEN))

        email = request.POST.get('email', '')
        membership = request.POST.get('membership', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        memberships = request.POST.get('memberships', '')
        lead_source = request.POST.get('lead_source', '')
        facebook_adset = request.POST.get('facebook_adset', '')
        discount_code = request.POST.get('discount_code', 'TELVI')
        gclid_field = request.POST.get('gclid_field', '')

        utm_source = request.POST.get('source', '')
        utm_campaign = request.POST.get('campaign', '')

        utm_content = request.POST.get('content', '')
        utm_term = request.POST.get('term', '')
        try:
            # if len(facebook_adset) < 3:
            # 	account = ''
            # elif facebook_adset[:3] == 'FA_':
            # 	account = "US Account"
            # else:
            # 	account = "VN Account"
            logger.info(
                "email: {} membership: {} name: {} phone: {} memberships: {} lead_source: {} facebook_adset: {} discount_code: {} gclid_field: {} utm_source: {} utm_campaign: {} utm_content: {} utm_term: {}".format(
                    email, memberships, name, phone, memberships,
                    lead_source, facebook_adset, discount_code, gclid_field, utm_source, utm_campaign, utm_content,
                    utm_term
                ))
        except Exception as e:
            logger.error("Failed to log: %s" % e)

        check = Leads.objects.filter(phone=phone).last()
        logger.info("Leads.objects.filter(phone=phone).last(): %s" % check)
        if check and lead_source != 'AT':
            now = timezone.now()
            time_check = now.replace(tzinfo=None) - check.created
            if time_check.total_seconds() / 60 < 840:
                return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

        # save lead to database
        try:
            lead = Leads(
                email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign,
                utm_content=utm_content, utm_term=utm_term
            )
            lead.save()
            logger.info("Sync lead to database %s" % lead)
        except Exception as e:
            logger.error("Failed to save lead: %s" % e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

        # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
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
                }
            ]
        }
        order_description, amount_order = self.get_amount(membership)
        is_mobile = False

        if self.isMobile(request):
            is_mobile = True
        try:
            response = requests.post(url, json=data, headers=headers)
            logger.info("Sync lead to ZohoCRM. URL: {} Data: {} headers: {} response.text: {}".format(
                url, data, headers, response.text))

            json_data = json.loads(response.text)["data"][0]
            logger.info('json_data from Zoho CRM %s' % json_data)
            id = json_data['details']['id']
            # update CRM ID
            lead.CRMID = id
            lead.save()
            logger.info('Update CRM ID to database')
            order_for_payoo = self.genarate_payoo_order(
                amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()

            return render(request, self.post_template,
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'type': 'LEAD',
                              'phone': phone,
                              'record_id': id,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': discount_code,
                              'payoo_checksum': payoo_checksum,
                              'order_for_payoo': order_for_payoo,
                              'is_mobile': is_mobile,
                              'price': int(amount_order)
                          })
        except Exception as e:
            logger.error("Error when sync lead to ZohoCRM: %s" % e)
            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, self.post_template,
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'type': 'LEAD',
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'order_for_payoo': order_for_payoo,
                              'payoo_checksum': payoo_checksum,
                              'discount_code': discount_code,
                              'is_mobile': is_mobile,
                              'price': int(amount_order)
                          })


@log_cookie_all_view_function
class NewPaymentCOD(NewPayment):
    get_template = 'vn/pay_now_payment_GET.html'
    post_template = 'vn/pay_now_no_online_payment_POST.html'

    def get_amount(self, membership):
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '537000'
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


@log_cookie_all_view_function
class PaymentInstapage(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no,
                             lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s_LEAD' % (membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                        '<name>' + name + '</name>' \
                                          '<phone>' + phone + '</phone>' \
                                                              '<address></address>' \
                                                              '<email>' + email + '</email>' \
                                                                                  '</customer>'

        xml_order = '<shops>' \
                    '<shop>' \
                    '<username>' + settings.PAYOO_USERNAME + '</username>' \
                                                             '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                                                                                                    '<session>' + session.decode(
            "utf-8") + '</session>' \
                       '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                                                              '<shop_domain>https://elsaspeak.com</shop_domain>' \
                                                              '<shop_back_url>' + shop_back_url + '</shop_back_url>' \
                                                                                                  '<order_no>' + str(
            order_no) + '</order_no>' \
                        '<order_cash_amount>' + amount_order + '</order_cash_amount>' \
                                                               '<order_ship_date>' + order_ship_date + '</order_ship_date>' \
                                                                                                       '<order_ship_days>0</order_ship_days>' \
                                                                                                       '<order_description>' + order_description + '</order_description>' \
                                                                                                                                                   '<notify_url>' + notify_url + '</notify_url>' \
                                                                                                                                                                                 '<validity_time>' + validity_time + '</validity_time>' \
                    + customer_info + \
                    '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    def post(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            tracking_instapage = request.GET.get('id')
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            discount_code = request.POST.get('discount_code')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
        except Exception as e:
            tracking_instapage = 15002536
            logger.error(e)

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
            logger.info("Sync lead from payment via Instapage to database")
        except Exception as e:
            logger.error("Error when lead to database")
            logger.error(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

        # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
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
                    "Account": account,
                }
            ]
        }
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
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
        is_mobile = False

        if self.isMobile(request):
            is_mobile = True
        try:
            # sync lead to CRM
            response = requests.post(url, json=data, headers=headers)
            logger.info("Sync lead from payment via Instapage to ZohoCRM")
            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            # update CRM ID
            lead.CRMID = id
            lead.save()
            logger.info("Update CRM ID from payment via Instapage to database")
            order_for_payoo = self.genarate_payoo_order(
                amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()

            return render(request, 'vn/pay_now_instapage_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'record_id': id,
                              'tracking_instapage': tracking_instapage,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': discount_code,
                              'payoo_checksum': payoo_checksum,
                              'order_for_payoo': order_for_payoo,
                              'is_mobile': is_mobile
                          })
        except Exception as e:
            logger.error("Error when sync lead from payment via Instapage to ZohoCRM")
            logger.error(e)

            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_instapage_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'tracking_instapage': tracking_instapage,
                              'phone': phone,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'order_for_payoo': order_for_payoo,
                              'payoo_checksum': payoo_checksum,
                              'discount_code': discount_code,
                              'is_mobile': is_mobile
                          })


@log_cookie_all_view_function
class Payment(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method', '')
        city = request.GET.get('city', '')
        district = request.GET.get('district', '')
        ward = request.GET.get('ward', '')
        note = request.GET.get('note', '')

        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error(e)

        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        if payment_method == 'CODPayment':
            payment_method = 'COD'
        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Payment_method": payment_method,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                    "City": city,
                    "District": district,
                    "Ward": ward,
                }],
                "wf_trigger": "true"
            }

            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/thank_pay_now_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    def post(self, request):

        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            city = request.POST.get('city', '')
            district = request.POST.get('district', '')
            ward = request.POST.get('ward', '')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
        except Exception as e:
            logger.error(e)
            city = ''
            district = ''
            ward = ''

        check = Leads.objects.filter(phone=phone).last()
        if check:
            now = timezone.now()
            time_check = now.replace(tzinfo=None) - check.created
            if time_check.total_seconds() / 60 < 840:
                return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
        except Exception as e:
            logger.error(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

        # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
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
                    "Account": account,
                    "City": city,
                    "District": district,
                    "Ward": ward,
                }
            ]
        }
        try:
            response = requests.post(url, json=data, headers=headers)

            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            # update CRM ID
            lead.CRMID = id
            lead.save()
            return render(request, 'vn/thank_pay_now_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'record_id': id,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': lead_source
                          })
        except Exception as e:
            logger.error(e)
            return render(request, 'vn/thank_pay_now_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': lead_source
                          })


@log_cookie_all_view_function
class PaymentNew(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now_new_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    def post(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            tracking_instapage = request.GET.get('id')
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
        except Exception as e:
            tracking_instapage = 15002536
            logger.error(e)

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
        except Exception as e:
            logger.error(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

        # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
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
                    "Account": account,
                }
            ]
        }

        try:
            response = requests.post(url, json=data, headers=headers)

            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            # update CRM ID
            lead.CRMID = id
            lead.save()
            return render(request, 'vn/pay_now_new_payment_POST.html',
                          {
                              'tracking_instapage': tracking_instapage,
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'record_id': id,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': lead_source
                          })
        except Exception as e:
            logger.error(e)
            return render(request, 'vn/pay_now_new_payment_POST.html',
                          {
                              'tracking_instapage': tracking_instapage,
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': lead_source
                          })


@log_cookie_all_view_function
class NewPaymentEvent(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no,
                             lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD' % (membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                        '<name>' + name + '</name>' \
                                          '<phone>' + phone + '</phone>' \
                                                              '<address></address>' \
                                                              '<email>' + email + '</email>' \
                                                                                  '</customer>'

        xml_order = '<shops>' \
                    '<shop>' \
                    '<username>' + settings.PAYOO_USERNAME + '</username>' \
                                                             '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                                                                                                    '<session>' + session.decode(
            "utf-8") + '</session>' \
                       '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                                                              '<shop_domain>https://elsaspeak.com</shop_domain>' \
                                                              '<shop_back_url>' + shop_back_url + '</shop_back_url>' \
                                                                                                  '<order_no>' + str(
            order_no) + '</order_no>' \
                        '<order_cash_amount>' + amount_order + '</order_cash_amount>' \
                                                               '<order_ship_date>' + order_ship_date + '</order_ship_date>' \
                                                                                                       '<order_ship_days>0</order_ship_days>' \
                                                                                                       '<order_description>' + order_description + '</order_description>' \
                                                                                                                                                   '<notify_url>' + notify_url + '</notify_url>' \
                                                                                                                                                                                 '<validity_time>' + validity_time + '</validity_time>' \
                    + customer_info + \
                    '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    def post(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            discount_code = request.POST.get('discount_code')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
        except Exception as e:
            logger.error(e)

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
        except Exception as e:
            logger.error(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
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
                    "Account": account,
                }
            ]
        }
        amount_order = '1795000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '659000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        is_mobile = False

        if self.isMobile(request):
            is_mobile = True
        try:
            response = requests.post(url, json=data, headers=headers)

            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            # update CRM ID
            lead.CRMID = id
            lead.save()
            order_for_payoo = self.genarate_payoo_order(
                amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_event_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'record_id': id,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': discount_code,
                              'payoo_checksum': payoo_checksum,
                              'order_for_payoo': order_for_payoo,
                              'is_mobile': is_mobile
                          })
        except Exception as e:
            logger.error(e)

            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_event_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'order_for_payoo': order_for_payoo,
                              'payoo_checksum': payoo_checksum,
                              'discount_code': discount_code,
                              'is_mobile': is_mobile
                          })


@log_cookie_all_view_function
class PaymentNonCOD(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        # update database
        if (record_id != None):
            logger.info("record id: ", record_id)
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
                logger.info('Payment NonCod Lead saved successfully: %s' % lead)
            except Exception as e:
                logger.error(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no,
                             lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD' % (membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                        '<name>' + name + '</name>' \
                                          '<phone>' + phone + '</phone>' \
                                                              '<address></address>' \
                                                              '<email>' + email + '</email>' \
                                                                                  '</customer>'

        xml_order = '<shops>' \
                    '<shop>' \
                    '<username>' + settings.PAYOO_USERNAME + '</username>' \
                                                             '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                                                                                                    '<session>' + session.decode(
            "utf-8") + '</session>' \
                       '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                                                              '<shop_domain>https://elsaspeak.com</shop_domain>' \
                                                              '<shop_back_url>' + shop_back_url + '</shop_back_url>' \
                                                                                                  '<order_no>' + str(
            order_no) + '</order_no>' \
                        '<order_cash_amount>' + amount_order + '</order_cash_amount>' \
                                                               '<order_ship_date>' + order_ship_date + '</order_ship_date>' \
                                                                                                       '<order_ship_days>0</order_ship_days>' \
                                                                                                       '<order_description>' + order_description + '</order_description>' \
                                                                                                                                                   '<notify_url>' + notify_url + '</notify_url>' \
                                                                                                                                                                                 '<validity_time>' + validity_time + '</validity_time>' \
                    + customer_info + \
                    '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    def post(self, request):
        try:
            OAUTH_TOKEN = get_zoho_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            discount_code = request.POST.get('discount_code')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
        except Exception as e:
            logger.error(e)

        # check = Leads.objects.filter(phone=phone).last()
        # if check:
        # 	now = timezone.now()
        # 	time_check = now - check.created
        # 	if time_check.total_seconds() / 60 < 840:
        # 		return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
        except Exception as e:
            logger.error(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

        # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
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
                    "Account": account,
                }
            ]
        }
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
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
        is_mobile = False

        if self.isMobile(request):
            is_mobile = True
        try:
            response = requests.post(url, json=data, headers=headers)

            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            # update CRM ID
            lead.CRMID = id
            lead.save()
            order_for_payoo = self.genarate_payoo_order(
                amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_non_cod_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'type': 'LEAD',
                              'phone': phone,
                              'record_id': id,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': discount_code,
                              'payoo_checksum': payoo_checksum,
                              'order_for_payoo': order_for_payoo,
                              'is_mobile': is_mobile
                          })
        except Exception as e:
            logger.error(e)

            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_non_cod_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'type': 'LEAD',
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'order_for_payoo': order_for_payoo,
                              'payoo_checksum': payoo_checksum,
                              'discount_code': discount_code,
                              'is_mobile': is_mobile
                          })

class PaymentDeal(View):

	def get(self, request, deal_id):
		if not deal_id:
			return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))
		deal_info = get_deal_from_deal_zoho(deal_id)
		logger.info("User payment by Deal with deal_id: %s" % deal_id)
		if deal_info:
			logger.info("User payment by Deal, deal info: %s" % deal_info)
			discount_code = 'TELVI'
			try:
				customer_info = get_info_from_contact_zoho(deal_info['Contact_Name']['id'])
				membership = 'lifetime_membership'
				if deal_info['Package_sold'].lower() == 'khoá học nói tiếng anh elsa 1 năm':
					membership = 'one_year_credit'
				if deal_info['Package_sold'].lower() == 'khoá học nói tiếng anh elsa 6 tháng':
					membership = 'six_months_credit'

				if deal_info['Package_sold'].lower() == 'khoá học nói tiếng anh elsa 3 tháng':
					membership = 'three_months_credit'

				if deal_info['Package_sold'].lower() == 'khoá học nói tiếng anh elsa 1 tháng':
					membership = 'one_month_credit'

				email = customer_info['Email']
				name = customer_info['Full_Name']
				phone = customer_info['Phone']
				lead_source = ''

			except Exception as e:
				logger.exception(e)
				return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))
			if not email:
				return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))
			paypal_ID = '2PJCQ3AV6RLFA'

			amount_order = '1965000'
			order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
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
			is_mobile = False

			if self.isMobile(request):
				is_mobile = True

			try:
				order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
															deal_id, discount_code)

				payoo_key = settings.PAYOO_KEY.encode()

				payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
				return render(request, 'vn/pay_now_payment_deal_GET.html',
							  {
								  'paypal_ID': paypal_ID,
								  'membership': membership,
								  'name': name,
								  'type': 'DEAL',
								  'email': email,
								  'phone': phone,
								  'record_id': deal_id,
								  'lead_source': lead_source,
								  'discount_code': discount_code,
								  'payoo_checksum': payoo_checksum,
								  'order_for_payoo': order_for_payoo,
								  'is_mobile': is_mobile
							  })
			except Exception as e:
				logger.exception(e)

				order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
															deal_id, lead_source)

				payoo_key = settings.PAYOO_KEY.encode()

				payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
				return render(request, 'vn/pay_now_payment_deal_GET.html',
							  {
								  'paypal_ID': paypal_ID,
								  'membership': membership,
								  'record_id': deal_id,
								  'name': name,
								  'email': email,
								  'type': 'DEAL',
								  'phone': phone,
								  # 'memberships': memberships,
								  'lead_source': lead_source,
								  'order_for_payoo': order_for_payoo,
								  'payoo_checksum': payoo_checksum,
								  'discount_code': discount_code,
								  'is_mobile': is_mobile
							  })

		logger.info("Can't get deal by deal_id: %s" % deal_id)
		return HttpResponseRedirect('/')

	@classmethod
	def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no, lead_source):

		order_description = urllib.parse.quote(order_description)
		shop_back_url = urllib.parse.quote('https://elsaspeak.com/payoo')
		notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
		today = timezone.now()
		next_day = today + datetime.timedelta(days=2)
		order_ship_date = today.strftime('%d/%m/%Y')
		validity_time = next_day.strftime('%Y%m%d%H%M%S')
		session = '%s__%s__%s__%s__DEAL' % (membership, phone, email, lead_source)

		session = base64.b64encode(session.encode('utf-8'))

		customer_info = '<customer>' \
			'<name>'+name+'</name>' \
			'<phone>'+phone+'</phone>' \
			'<address></address>' \
			'<email>'+email+'</email>' \
			'</customer>'

		xml_order = '<shops>' \
			'<shop>' \
			'<username>'+settings.PAYOO_USERNAME+'</username>' \
			'<shop_id>'+settings.PAYOO_SHOP_ID+'</shop_id>' \
			'<session>'+session.decode("utf-8") + '</session>' \
			'<shop_title>'+settings.SHOP_TITLE+'</shop_title>' \
			'<shop_domain>https://elsaspeak.com</shop_domain>' \
			'<shop_back_url>'+shop_back_url+'</shop_back_url>' \
			'<order_no>'+str(order_no)+'</order_no>' \
			'<order_cash_amount>'+amount_order+'</order_cash_amount>' \
			'<order_ship_date>'+order_ship_date+'</order_ship_date>' \
			'<order_ship_days>0</order_ship_days>' \
			'<order_description>'+order_description+'</order_description>' \
			'<notify_url>'+notify_url+'</notify_url>' \
			'<validity_time>'+validity_time+'</validity_time>' \
			+ customer_info +\
			'</shop>' \
			'</shops>'
		return xml_order

	def isMobile(self, request):
		MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

		if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
			return True
		else:
			return False


class PayooForm(View):

	def get(self, request):

		membership = request.GET.get('membership', '')
		email = request.GET.get('email', '')
		record_id = request.GET.get('record_id', '')
		name = request.GET.get('name', '')
		phone = request.GET.get('phone', '')
		discount_code = request.GET.get('discount_code', '')
		type = request.GET.get('type', 'LEAD')

		amount_order = '1965000'
		order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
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

		try:
			order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
														record_id, discount_code)

			payoo_key = settings.PAYOO_KEY.encode()

			payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
			return HttpResponse(json.dumps({'order_for_payoo': order_for_payoo, 'payoo_checksum': payoo_checksum}), content_type='application/json')
		except Exception as e:
			logger.exception(e)

			order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
														deal_id, lead_source)

			payoo_key = settings.PAYOO_KEY.encode()

			payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
			return HttpResponse(json.dumps({'order_for_payoo': order_for_payoo, 'payoo_checksum': payoo_checksum}),
								content_type='application/json')

	@classmethod
	def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no, lead_source):

		order_description = urllib.parse.quote(order_description)
		shop_back_url = urllib.parse.quote('https://elsaspeak.com/payoo')
		notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
		today = timezone.now()
		next_day = today + datetime.timedelta(days=2)
		order_ship_date = today.strftime('%d/%m/%Y')
		validity_time = next_day.strftime('%Y%m%d%H%M%S')
		session = '%s__%s__%s__%s__LEAD' % (membership, phone, email, lead_source)

		session = base64.b64encode(session.encode('utf-8'))

		customer_info = '<customer>' \
			'<name>'+name+'</name>' \
			'<phone>'+phone+'</phone>' \
			'<address></address>' \
			'<email>'+email+'</email>' \
			'</customer>'

		xml_order = '<shops>' \
			'<shop>' \
			'<username>'+settings.PAYOO_USERNAME+'</username>' \
			'<shop_id>'+settings.PAYOO_SHOP_ID+'</shop_id>' \
			'<session>'+session.decode("utf-8") + '</session>' \
			'<shop_title>'+settings.SHOP_TITLE+'</shop_title>' \
			'<shop_domain>https://elsaspeak.com</shop_domain>' \
			'<shop_back_url>'+shop_back_url+'</shop_back_url>' \
			'<order_no>'+str(order_no)+'</order_no>' \
			'<order_cash_amount>'+amount_order+'</order_cash_amount>' \
			'<order_ship_date>'+order_ship_date+'</order_ship_date>' \
			'<order_ship_days>0</order_ship_days>' \
			'<order_description>'+order_description+'</order_description>' \
			'<notify_url>'+notify_url+'</notify_url>' \
			'<validity_time>'+validity_time+'</validity_time>' \
			+ customer_info +\
			'</shop>' \
			'</shops>'
		return xml_order

	def isMobile(self, request):
		MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

		if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
			return True
		else:
			return False


class MomoUrl(View):

	@classmethod
	def get_momo_pay_url(self, membership, email, phone, discount_code, record_id, name, type):
		amount = '1965000'
		order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
		if membership == 'one_year_credit':
			order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
			amount = '865000'
		if membership == 'six_months_credit':
			order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
			amount = '489000'
		if membership == 'three_months_credit':
			order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
			amount = '289000'
		if membership == 'one_month_credit':
			order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
			amount = '99000'
		if not type:
			type = 'LEAD'
		partnerCode = settings.MOMO_PARTNER_CODE
		accessKey = settings.MOMO_ACCESS_KEY
		serectkey = settings.MOMO_SECRET_KEY
		orderInfo = order_description
		returnUrl = "https://elsaspeak.com/new-payment/thank-you/momo"
		notifyurl = "https://elsaspeak.com/notify_momo"
		amount = amount
		orderId = record_id
		requestId = '%s__%s__%s__%s__%s' % (membership, phone, email, discount_code, type)
		requestId = base64.b64encode(requestId.encode('utf-8'))
		requestType = "captureMoMoWallet"
		extraData = name
		rawSignature = "partnerCode=" + partnerCode + "&accessKey=" + accessKey + "&requestId=" + requestId.decode(
			"utf-8") + "&amount=" + amount + "&orderId=" + orderId + "&orderInfo=" + orderInfo + "&returnUrl=" + returnUrl + "&notifyUrl=" + notifyurl + "&extraData=" + extraData
		h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
		signature = h.hexdigest()
		body = {
			'partnerCode': partnerCode,
			'accessKey': accessKey,
			'requestId': requestId.decode("utf-8"),
			'amount': amount,
			'orderId': orderId,
			'orderInfo': orderInfo,
			'returnUrl': returnUrl,
			'notifyUrl': notifyurl,
			'extraData': extraData,
			'requestType': requestType,
			'signature': signature
		}
		momo_endpoint = settings.MOMO_ENDPOINT
		response = requests.post(momo_endpoint, json=body)
		try:
			return json.loads(response.text)['payUrl']
		except Exception as e:
			logger.error('Exception call momo url {}'.format(e))
			return 'https://elsaspeak.com'

	def get(self, request):
		membership = request.GET.get('membership', '')
		email = request.GET.get('email', '')
		record_id = request.GET.get('record_id', '')
		name = request.GET.get('name', '')
		phone = request.GET.get('phone', '')
		discount_code = request.GET.get('discount_code', '')
		type = request.GET.get('type', 'LEAD')
		pay_url = self.get_momo_pay_url(membership, email, phone,
										discount_code, record_id, name, type)

		return HttpResponse(json.dumps({'pay_url': pay_url}), content_type='application/json')


class MomoUrlEvent(View):

	@classmethod
	def get_momo_pay_url(self, membership, email, phone, discount_code, record_id, name, type):
		amount = '1795000'
		order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
		if membership == 'one_year_credit':
			order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
			amount = '659000'
		if membership == 'six_months_credit':
			order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
			amount = '489000'
		if membership == 'three_months_credit':
			order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
			amount = '289000'
		if membership == 'one_month_credit':
			order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
			amount = '99000'

		if not type:
			type = 'LEAD'
		partnerCode = settings.MOMO_PARTNER_CODE
		accessKey = settings.MOMO_ACCESS_KEY
		serectkey = settings.MOMO_SECRET_KEY
		orderInfo = order_description
		returnUrl = "https://elsaspeak.com/new-payment/thank-you/momo"
		notifyurl = "https://elsaspeak.com/notify_momo"
		amount = amount
		orderId = record_id
		requestId = '%s__%s__%s__%s__%s' % (membership, phone, email, discount_code, type)
		requestId = base64.b64encode(requestId.encode('utf-8'))
		requestType = "captureMoMoWallet"
		extraData = name
		rawSignature = "partnerCode=" + partnerCode + "&accessKey=" + accessKey + "&requestId=" + requestId.decode(
			"utf-8") + "&amount=" + amount + "&orderId=" + orderId + "&orderInfo=" + orderInfo + "&returnUrl=" + returnUrl + "&notifyUrl=" + notifyurl + "&extraData=" + extraData
		h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
		signature = h.hexdigest()
		body = {
			'partnerCode': partnerCode,
			'accessKey': accessKey,
			'requestId': requestId.decode("utf-8"),
			'amount': amount,
			'orderId': orderId,
			'orderInfo': orderInfo,
			'returnUrl': returnUrl,
			'notifyUrl': notifyurl,
			'extraData': extraData,
			'requestType': requestType,
			'signature': signature
		}
		momo_endpoint = settings.MOMO_ENDPOINT
		response = requests.post(momo_endpoint, json=body)
		try:
			return json.loads(response.text)['payUrl']
		except Exception as e:
			return 'https://elsaspeak.com'

	def get(self, request):
		membership = request.GET.get('membership', '')
		email = request.GET.get('email', '')
		record_id = request.GET.get('record_id', '')
		name = request.GET.get('name', '')
		phone = request.GET.get('phone', '')
		discount_code = request.GET.get('discount_code', '')
		type = request.GET.get('type', '')
		pay_url = self.get_momo_pay_url(membership, email, phone,
										discount_code, record_id, name, type)

		return HttpResponse(json.dumps({'pay_url': pay_url}), content_type='application/json')


class PaymentLead(View):
	@classmethod
	def get_oauth_token(self):
		CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
		CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
		REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
		URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
			"&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
		try:
			response = requests.post(URL)
			ACCESS_TOKEN = json.loads(response.text)["access_token"]
			return ACCESS_TOKEN
		except Exception as e:
			logger.error(e)
			return ""

	def get(self, request, lead_id):
		redirect_url = request.META.get('HTTP_REFERER', '/')
		if not is_safe_url(redirect_url, allowed_hosts={'elsaspeak.com'}, require_https=True):
			logger.warning(f'redirect url {redirect_url} is not safe')
			redirect_url = '/'

		try:
			OAUTH_TOKEN = get_zoho_token()
		except Exception as e:
			logger.error(e)
			request.session["access_token"] = self.get_oauth_token()
			OAUTH_TOKEN = request.session["access_token"]

		if not lead_id:
			return HttpResponseRedirect(redirect_url)
		lead_info = get_lead_by_lead_id(lead_id, OAUTH_TOKEN)
		logger.info("User payment by Lead with lead_id %s" % lead_id)
		if lead_info:
			logger.info("User payment by Lead, lead info: %s" % lead_info)
			discount_code = 'TELVI'
			try:
				json_data = json.loads(lead_info)["data"][0]
				email = json_data['Email']
				membership = json_data['Package']
				name = json_data['Full_Name']
				phone = json_data['Phone']
				memberships = json_data['Package']
				lead_source = json_data['Lead_Source']

			except Exception as e:
				logger.error(e)
				return HttpResponseRedirect(redirect_url)
			if not email:
				return HttpResponseRedirect(redirect_url)
			paypal_ID = '2PJCQ3AV6RLFA'

			amount_order = '1965000'
			order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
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
			is_mobile = False

			if self.isMobile(request):
				is_mobile = True

			try:
				order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
															lead_id, discount_code)

				payoo_key = settings.PAYOO_KEY.encode()

				payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
				return render(request, 'vn/pay_now_payment_lead_GET.html',
							  {
								  'paypal_ID': paypal_ID,
								  'membership': membership,
								  'name': name,
								  'email': email,
								  'type': 'LEAD',
								  'phone': phone,
								  'record_id': lead_id,
								  'memberships': memberships,
								  'lead_source': lead_source,
								  'discount_code': discount_code,
								  'payoo_checksum': payoo_checksum,
								  'order_for_payoo': order_for_payoo,
								  'is_mobile': is_mobile
							  })
			except Exception as e:
				logger.error(e)

				order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
															lead_id, lead_source)

				payoo_key = settings.PAYOO_KEY.encode()

				payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
				return render(request, 'vn/pay_now_payment_lead_GET.html',
							  {
								  'paypal_ID': paypal_ID,
								  'membership': membership,
								  'record_id': lead_id,
								  'name': name,
								  'email': email,
								  'type': 'LEAD',
								  'phone': phone,
								  'memberships': memberships,
								  'lead_source': lead_source,
								  'order_for_payoo': order_for_payoo,
								  'payoo_checksum': payoo_checksum,
								  'discount_code': discount_code,
								  'is_mobile': is_mobile
							  })

		logger.info("can't get lead by id %s" % lead_id)
		return HttpResponseRedirect(redirect_url)

	@classmethod
	def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no, lead_source):

		order_description = urllib.parse.quote(order_description)
		shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
		notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
		today = timezone.now()
		next_day = today + datetime.timedelta(days=2)
		order_ship_date = today.strftime('%d/%m/%Y')
		validity_time = next_day.strftime('%Y%m%d%H%M%S')
		session = '%s__%s__%s__%s__LEAD' % (membership, phone, email, lead_source)

		session = base64.b64encode(session.encode('utf-8'))

		customer_info = '<customer>' \
			'<name>'+name+'</name>' \
			'<phone>'+phone+'</phone>' \
			'<address></address>' \
			'<email>'+email+'</email>' \
			'</customer>'

		xml_order = '<shops>' \
			'<shop>' \
			'<username>'+settings.PAYOO_USERNAME+'</username>' \
			'<shop_id>'+settings.PAYOO_SHOP_ID+'</shop_id>' \
			'<session>'+session.decode("utf-8") + '</session>' \
			'<shop_title>'+settings.SHOP_TITLE+'</shop_title>' \
			'<shop_domain>https://elsaspeak.com</shop_domain>' \
			'<shop_back_url>'+shop_back_url+'</shop_back_url>' \
			'<order_no>'+str(order_no)+'</order_no>' \
			'<order_cash_amount>'+amount_order+'</order_cash_amount>' \
			'<order_ship_date>'+order_ship_date+'</order_ship_date>' \
			'<order_ship_days>0</order_ship_days>' \
			'<order_description>'+order_description+'</order_description>' \
			'<notify_url>'+notify_url+'</notify_url>' \
			'<validity_time>'+validity_time+'</validity_time>' \
			+ customer_info +\
			'</shop>' \
			'</shops>'
		return xml_order

	def isMobile(self, request):
		MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

		if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
			return True
		else:
			return False


class AjaxPayment(View):

	def post(self, request):
		try:
			OAUTH_TOKEN = get_zoho_token()
		except Exception as e:
			logger.error(e)
			OAUTH_TOKEN = refresh_token()
		try:
			email = request.POST.get('email')
			membership = request.POST.get('membership')
			name = request.POST.get('name')
			phone = request.POST.get('phone')
			facebook_adset = request.POST.get('facebook_adset')
			utm_source = request.POST.get('source')
			utm_campaign = request.POST.get('campaign')
			discount_code = request.POST.get('discount_code')
			logger.info("{} purchased {} from {} through facebook_adset {} with discount_code {}. Campaign: {}".format(email,
				membership, utm_source, facebook_adset, discount_code, utm_campaign)
						)
		except Exception as e:
			logger.error("Get Post params failed: ", e)

		check = Leads.objects.filter(phone=phone).last()
		if check:
			now = timezone.now()
			time_check = now.replace(tzinfo=None) - check.created
			if time_check.total_seconds() / 60 < 840:
				return HttpResponse(json.dumps({'record_id': check.CRMID}), content_type='application/json')

		try:
			lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=discount_code,
						 utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
			lead.save()
		except Exception as e:
			logger.error(e)

		url = "https://www.zohoapis.com/crm/v2/Leads"

		headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
		data = {
			"data": [
				{
					"Last_Name": name,
					"Phone": phone,
					"Email": email,
					"Lead_Source": discount_code,
					"Package": membership,
					"FB_AD_SET": facebook_adset,
					"UTM_Source": utm_source,
					"UTM_Campaign": utm_campaign,
				}
			]
		}

		try:
			response = requests.post(url, json=data, headers=headers)
			json_data = json.loads(response.text)["data"][0]
			id = json_data['details']['id']
			lead.CRMID = id
			lead.save()
			return HttpResponse(json.dumps({'record_id': id}), content_type='application/json')
		except Exception as e:
			logger.error(e)
			return HttpResponse(json.dumps({'record_id': ''}), content_type='application/json')

class BasePaymentView(BaseView):

    gsheet_client = None
    email_template_folder = 'emails'
    to_email = 'vien@elsanow.io'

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

    def send_email(self, name, to_email, voucher_list, discount_code, country):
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
            d = {'name': name, 'voucher_list': voucher_list, 'discount_code': discount_code, 'customer_email': to_email}
            subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
            to_list = ['vien@elsanow.io', to_email]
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
class PaymentNew(BaseLeadView):
    get_template = 'vn/pay_now_new_payment_GET.html'
    post_template = 'vn/pay_now_new_payment_POST.html'
    paypal_ID = '2PJCQ3AV6RLFA'
    add_payoo_param = False
    prefix_default = ''

    def extra_params(self, request):
        return {'tracking_instapage': request.GET.get('id', 15002536)}

    def get_discount_code(self, request, prefix_default=''):
        return request.POST.get('lead_source', prefix_default)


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

# url(r"^payment_pmax$", lead_views.Payment.as_view(), name="payment_pmax"),  # (only) api (POST) (payment-form)
# url(r"^vn-special-payment-pmax$", lead_views.Payment.as_view(), name="vn-special-payment-pmax"),
# url(r"^payment_chin$", lead_views.Payment.as_view(), name="payment_chin"),
# url(r"^vn-special-payment-chin$", lead_views.Payment.as_view(), name="vn-special-payment-chin"),
# url(r"^payment1$", lead_views.Payment.as_view(), name="payment1"),
# url(r"^payment-vn-1-year$", lead_views.Payment.as_view(), name="payment-one-year"),
# url(r"^payment-vn-lifetime$", lead_views.Payment.as_view(), name="payment-lifetime"),
# url(r"^payment_at$", lead_views.Payment.as_view(), name="payment_at"),

# url(r"^payment2$", lead_views.Payment.as_view(), name="payment2"),
# url(r"^payment5$", lead_views.Payment.as_view(), name="payment5"),
# url(r"^payment-a", lead_views.PaymentNew.as_view(), name="payment-a"),
# url(r"^payment-b", lead_views.PaymentNew.as_view(), name="payment-b"),
# url(r"^payment-c", lead_views.PaymentNew.as_view(), name="payment-c"),
url(r"^payment-instapage", lead_views.PaymentInstapage.as_view(), name="payment-instapage"),

@log_cookie_all_view_function
class Payment(BaseLeadView):
    post_template = 'vn/thank_pay_now_payment_POST.html'
    paypal_ID = '2PJCQ3AV6RLFA'
    add_payoo_param = False
    prefix_default = ''

    def get_discount_code(self, request, prefix_default=''):
        return request.POST.get('lead_source', prefix_default)


class ElsaVNChinMedia(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/vn_chin_media.html', {"facebook_adset": facebook_adset,
                                                         "source": source,
                                                         "campaign": campaign,
                                                         "term": term,
                                                         "content": content,
                                                         "lead_source": "CHIN_MEDIA"
                                                         })

class ElsaVNPMax(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "
        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')

        return render(request, 'vn/vn_pmax.html', {"facebook_adset": facebook_adset,
                                                   "source": source,
                                                   "campaign": campaign,
                                                   "lead_source": "PMAX",
                                                   "term": term,
                                                   "content": content
                                                   })



class ElsaVNOneYear(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info("User visit landing page vn-1-year from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
            facebook_adset, source, campaign, term, content))

        return render(request, 'vn/new_index_split_price.html', {"facebook_adset": facebook_adset,
                                                                 "source": source,
                                                                 "campaign": campaign,
                                                                 "term": term,
                                                                 "content": content,
                                                                 "lead_source": "LP4-1-year",
                                                                 "is_one_year": True,
                                                                 "discount_code": "TELVI"
                                                                 })




class ElsaVNLifetime(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/new_index_split_price.html', {"facebook_adset": facebook_adset,
                                                                 "source": source,
                                                                 "campaign": campaign,
                                                                 "term": term,
                                                                 "content": content,
                                                                 "lead_source": "LP3-lifetime",
                                                                 "is_one_year": False,
                                                                 })




class ElsaVNTest(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/new_index_test.html', {"facebook_adset": facebook_adset,
                                                          "source": source,
                                                          "campaign": campaign,
                                                          "term": term,
                                                          "content": content,
                                                          "lead_source": "LP1"
                                                          })
        # return render(request, 'vn/index.html', {
        # 'paypal_ID': '2PJCQ3AV6RLFA',
        # # 'membership': 'lifetime_membership'
        # })


class ElsaVNSPECIALPMAX(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/vn_pmax_special.html', {"facebook_adset": facebook_adset,
                                                           "source": source,
                                                           "campaign": campaign,
                                                           "content": content,
                                                           "term": term,
                                                           "lead_source": "PMAX"
                                                           })

class ElsaEvent(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/new_index_event.html', {"facebook_adset": facebook_adset,
                                                           "source": source,
                                                           "campaign": campaign,
                                                           "term": term,
                                                           "content": content,
                                                           "lead_source": "EVEIVY",
                                                           "discount_code": "EVEIVY"
                                                           })


# url(r"^vn-pmax$", views.ElsaVNPMax.as_view(), name="vn-pmax"),
# url(r"^vn-chin$", views.ElsaVNChinMedia.as_view(), name="vn-chin"),
# url(r"^vn-1-year$", views.ElsaVNOneYear.as_view(), name="vn-one-year"),
# url(r"^vn-lifetime$", views.ElsaVNLifetime.as_view(), name="vn-lifetime$"),
# url(r"^vn-special-pmax$", views.ElsaVNSPECIALPMAX.as_view(), name="vn-special-pmax"),
# url(r"^vn-special-chin$", views.ElsaVNSPECIALCHIN.as_view(), name="vn-special-chin"),
# url(r"^event$", views.ElsaEvent.as_view(), name="vn"),
url(r"^new-payment-event$", lead_views.NewPaymentEvent.as_view(), name="new-payment-event"),
# url(r"^thaygiaothuan$", views.ThayGiaoThuan.as_view(), name="thaygiaothuan"),

class ThayGiaoThuan(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
        # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        logger.info(
            "User visit affiliate page thaygiaothuan from adset: {} - source: {} - campaign: {}".format(facebook_adset, source,
                                                                                                        campaign))
        return render(request, 'vn/new_index.html', {"facebook_adset": facebook_adset,
                                                     "source": source,
                                                     "campaign": campaign,
                                                     "lead_source": "thaygiaothuan",
                                                     "discount_code": "TELVI"
                                                     })

class ElsaVNSPECIALCHIN(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/vn_chin_special.html', {"facebook_adset": facebook_adset,
                                                           "source": source,
                                                           "campaign": campaign,
                                                           "content": content,
                                                           "term": term,
                                                           "lead_source": "CHIN_MEDIA"
                                                           })

class FamilyPromotion(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info("User visit landing page LP5-Bame from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
            facebook_adset, source, campaign, term, content))
        return render(request, 'vn/family_promotion.html', {"facebook_adset": facebook_adset,
                                                            "source": source,
                                                            "campaign": campaign,
                                                            "term": term,
                                                            "content": content,
                                                            "lead_source": "lp5-bame"
                                                            })

class ElsaVN(BaseLandingView):
    get_template = 'vn/new_index.html'
    lead_source = "LP1"
    payment_url = '/new-payment'
    prefix = 'TELVI'
    url = '/vn'


# class ElsaVNCOD(ElsaVN):
#     get_template = 'vn/new_index_cod.html'
#     lead_source = "Promo-BlackFri"
#     url = '/vn-blackfriday'
#     payment_url = '/new-payment-no-online'


class ElsaVNNewYear(ElsaVN):
    get_template = 'vn/new_index_newyeareve.html'
    lead_source = "newyeareve"
    url = '/vn-newyeareve'
    payment_url = '/new-payment-newyeareve'



class LearnWithAI(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.error("Error getting facebook_adset: %s" % e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info("User visit landing page Learn with AI from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
            facebook_adset, source, campaign, term, content))

        return render(request, 'vn/learn_with_ai.html', {"facebook_adset": facebook_adset,
                                                         "source": source,
                                                         "campaign": campaign,
                                                         "term": term,
                                                         "content": content,
                                                         "lead_source": "LP08",
                                                         "discount_code": "TELVI"
                                                         })



class SpeakWithAI(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
        except Exception as e:
            logger.error("Error getting facebook_adset: %s" % e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')

        logger.info("User visit landing page Speak with AI from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
            facebook_adset, source, campaign, term, content))

        return render(request, 'vn/speak_with_ai.html', {"facebook_adset": facebook_adset,
                                                         "source": source,
                                                         "campaign": campaign,
                                                         "term": term,
                                                         "content": content,
                                                         "lead_source": "LP10",
                                                         "discount_code": "TELVI"
                                                         })


class Adgo(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/agency/adgo.html', {"facebook_adset": facebook_adset,
                                                       "source": source,
                                                       "campaign": campaign,
                                                       "term": term,
                                                       "content": content,
                                                       "lead_source": "OP",
                                                       "discount_code": "TELVI"
                                                       })


class OnlinePayment(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/online_payment.html', {"facebook_adset": facebook_adset,
                                                          "source": source,
                                                          "campaign": campaign,
                                                          "term": term,
                                                          "content": content,
                                                          "lead_source": "OP1",
                                                          "discount_code": "TELVI"
                                                          })
	



class ElsaVNAT(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/vn_at.html', {"facebook_adset": facebook_adset,
                                                 "source": source,
                                                 "campaign": campaign,
                                                 "lead_source": "AT",
                                                 "discount_code": "TELVI",
                                                 "term": term,
                                                 "content": content
                                                 })

class ElsaVNSPECIAL(BaseLandingView):
    get_template = 'vn/vn_alternate_options.html'
    lead_source = 'LP2'
    url = 'vn-special'
    payment_url = '/new-payment'
    prefix = 'TELVI'


class ElsaVNSPECIALGOOGLE(ElsaVNSPECIAL):
    get_template = 'vn/vn_alternate_options_google.html'
    lead_source = 'LP02-google'
    url = 'vn-google'
    payment_url = '/new-payment-google'
    prefix = 'TELVI'
	
	
class LearningEnglish(View):
    def get(self, request):
        page_template = 'vn/lp12_chuantienganh.html'
        return render(request, page_template, {
            'lead_source': 'LP12',
            'deal_name': '',
            'discount_code': '',
            'online_code': '',
            'paypal_code': '',
            'facebook_ids': facebook_ids()
        })

@log_cookie_all_view_function
class NewPaymentEvent(BaseLeadView):
    """
    Special prices
    """
    post_template = 'vn/pay_now_event_payment_POST.html'
    paypal_ID = '2PJCQ3AV6RLFA'
    add_payoo_param = True

    @staticmethod
    def get_amount(membership, *args, **kwargs):
        amount_order = '1795000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '659000'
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


@log_cookie_all_view_function
class PaymentInstapage(BaseLeadView):
    post_template = 'vn/pay_now_instapage_payment_POST.html'
    paypal_ID = '2PJCQ3AV6RLFA'

    def extra_params(self, request):
        return {'tracking_instapage': request.GET.get('id', 15002536)}


class MissLan(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Miss Lan",
			"discount_code": "talk2misslan",
			# "paypal_ID": "QSWC72MNENPWA", #shopping cart
			"paypal_ID": "8JUX86JK3X932",  # buy now
		})


class MyNguyen(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "My Nguyen",
			"discount_code": "MyNguyen",
			# "paypal_ID": "J7A77H2MD7ZZ8",
			"paypal_ID": "XWUEBGJYU8DYQ",  # buy now
		})


class NgocBach(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Ngoc Bach",
			"discount_code": "NGOCBACH",
			# "paypal_ID": "KZJBS9LPKUFUG", #add to cart
			"paypal_ID": "ZT74EVXT8JB22",  # buy now
		})


class NgoDat(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Dat Ngo with ELSA",
			"discount_code": "ngotongminhdat",
			"paypal_ID": "MJG42MHQ9Q3KG",  # buy now
		})


class NhiTran(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Nhi Tran",
			"discount_code": "NhiTran",
			# "paypal_ID": "5X7984NERRZ22", #shopping cart
			"paypal_ID": "ARB3H3KWRXW9E",  # buy now
		})


class NoiChuan(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Tu Hoc Noi Chuan Giong My",
			"discount_code": "tu-hoc-noi-chuan-giong-my",
			# "paypal_ID": "3G9PT3J9N53DU", #shopping cart
			"paypal_ID": "TBULNHTDUBQ92",  # buy now
		})


class OpenM(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "OPENM",
			"discount_code": "OPENM",
			"paypal_ID": "D8FZJ5KRZ98QG",  # vu@elsanow.io
		})


class PhatNguyen(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "PHAT NGUYEN",
			"discount_code": "PHATNGUYEN",
			"paypal_ID": "R2Y3J8N27DCDC",
		})


class PhucNguyen(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "PHUC NGUYEN",
			"discount_code": "PHUCNGUYEN",
			"paypal_ID": "7QVQZTDGU4HH4",
		})


class SeanLaurence(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Sean Laurence",
			"discount_code": "laurence.sean",
			# "paypal_ID": "TVE9U9UGTAMUU", #shopping cart
			"paypal_ID": "F89UBURUPW9B8",  # buy now
		})


class Singapore(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Singapore",
			"discount_code": "ELSASINGAPORE",
			# "paypal_ID": "TVE9U9UGTAMUU", #shopping cart
			"paypal_ID": "JAREFM6GFTG62",  # buy now
		})


class ThaiDinh(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Thai Dinh",
			"discount_code": "ThaiDinh",
			# "paypal_ID": "AQB7CJK99ANPL", #shopping cart
			"paypal_ID": "9GUGN5LFR93GA",  # buy now

		})


class ThanhLam(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Thanh Lam",
			"discount_code": "ThanhLam",
			# "paypal_ID": "MT78WZU2Z63C8", #shopping cart
			"paypal_ID": "ARB3H3KWRXW9E",  # buy now
		})


class TrangDang(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Trang Dang",
			"discount_code": "TrangDang",
			# "paypal_ID": "KZJBS9LPKUFUG", #add to cart
			"paypal_ID": "AHWZNSJZM7EY8",  # buy now
		})


class TrucQuynh(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Truc Quynh",
			"discount_code": "TRUCQUYNH",
			"paypal_ID": "EN8D48XKH3JH2",  # buy now
		})


class Willielts(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Will IELTS",
			"discount_code": "willielts",
			# "paypal_ID": "HFPSGEK5XCTG2", #shopping cart
			"paypal_ID": "SAL9TQAE98Y4J",  # buy now
		})


class Vacc(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "VACC2017",
			"discount_code": "VACC2017",
			# "paypal_ID": "6LKUCWGRJFHUU", #shopping cart
			"paypal_ID": "KTN2WAY2AKUSQ",  # buy now
		})


class VietLuan(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Hotrovietluan with ELSA",
			"discount_code": "HOTROVIETLUAN",
			"paypal_ID": "VCHWCFV6Y89B4",  # buy now
		})


class UCAN(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "UCAN",
			"discount_code": "UCAN",
			# "paypal_ID": "8D7XNDNMAZGNY", #shopping cart
			"paypal_ID": "KG4ANL29YBQSU",  # buy now
		})


class APC(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "APC",
			"discount_code": "APC",
			"paypal_ID": "JPYP47ZF8Z7CN",  # shopping cart
			"discount": "20%",
		})


class ASEM(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "ASEMLINK",
			"discount_code": "ASEMLINK",
			"paypal_ID": "Z7YXU5KKQ4MSQ",  # shopping cart
		})


class BacDuong(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Bac Duong",
			"discount_code": "BacDuong",
			"paypal_ID": "F6G98ETB3NW66",  # shopping cart
			"paypal_ID": "AH83J62JZMZHQ",  # buy now
		})


class CoQuynh(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Co Quynh",
			"discount_code": "CoQuynh",
			"paypal_ID": "SFAP8SWFGBNBG",  # buy now
		})


class DreamPlex(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "DreamPlex",
			"discount_code": "DreamPlex",
			"paypal_ID": "VDTJ9GDLPDLB8",  # shopping cart
			"discount": "10%",
		})


class ECCYL(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "ECCYL",
			"discount_code": "ECCYL",
			"paypal_ID": "XUSW2C2HHRAYL",  # buy now
		})


class EnglishVlog(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "EnglishVlog",
			"discount_code": "EnglishVlog",
			"paypal_ID": "MQPG37485YVKE",  # buy now
		})


class FptDay(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Elsa",
			"discount_code": "FPTDAY",
			# "paypal_ID": "EWHE95J5VH9NY", #shopping cart
			"paypal_ID": "7R5YZNCS796RL",  # buy now
		})


class FreeShare(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Free Share",
			"discount_code": "FREESHARE",
			"paypal_ID": "JEUL2KKQTHXUU",  # buy now
		})


class HoaVan(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Hoa Van",
			"discount_code": "HoaVan",
			# "paypal_ID": "WDNRXMJ47U4T2", #shopping cart
			"paypal_ID": "6UWD9Y2KZGCEE",  # buy now
		})


class HocTiengAnhTronDoi(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Hoctienganhtrondoi",
			"discount_code": "Hoctienganhtrondoi",
			"paypal_ID": "94DB85ZL4ECSN",  # buy now
		})


class TiengAnhCoThuy(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Tieng anh Co Thuy with ELSA",
			"discount_code": "tienganhcothuy",
			"paypal_ID": "UXK6S843YC7BE",  # buy now
		})


class IDP(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "IDP",
			"congrats_msg": "Congratulations!",
			"discount_code": "IDP",
			"paypal_ID": "CUUN5TZGPQYU8",  # automated buy nowx at payment@elsanow.io
			"vn_congrats_message": "none !important",
		})


class IELTS(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "TU HOC IELTS 9.0",
			"congrats_msg": "Congratulations!",
			"discount_code": "IELTS",
			"paypal_ID": "MJ6GRNQ4RR6K6",  # automated buy nowx at payment@elsanow.io
			"vn_congrats_message": "none !important",
		})


class MaxIP(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "MAXIP",
			"congrats_msg": "Congratulations!",
			"discount_code": "MAXIP",
			"paypal_ID": "3G2VBYDY9M7AG",  # automated buy nowx at payment@elsanow.io
			"vn_congrats_message": "none !important",
		})


class CleverSun(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "CLEVERSUN",
			"congrats_msg": "Congratulations!",
			"discount_code": "CLEVERSUN",
			"paypal_ID": "EMPCCK7W34D5N",  # automated buy nowx at payment@elsanow.io
			"vn_congrats_message": "none !important",
		})


class Clbsv(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "CLBSV",
			"congrats_msg": "Congratulations!",
			"discount_code": "CLBSV",
			"paypal_ID": "MJ6GRNQ4RR6K6",  # automated buy nowx at payment@elsanow.io
			"vn_congrats_message": "none !important",
		})


class KennyN(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Kenny N",
			"discount_code": "KennyN",
			# "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
			"paypal_ID": "NGSTJXJTHSLQC",  # buy now
		})


class KhuyenHoc(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "IELTS - HP ACADEMY",
			"discount_code": "KHUYENHOC",
			# "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
			"paypal_ID": "LFHPN2CHBDJT4",  # buy now
		})


class LeKha(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "LEKHAMART",
			"discount_code": "LEKHAMART",
			"paypal_ID": "MMX6LFTV9S9FU",  # buy now
		})


class MoonESL(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Moon ESL",
			"discount_code": "MoonESL",
			# "paypal_ID": "EHSNW95MCPGG2", #shopping cart
			"paypal_ID": "7TXDFAHVWWN3S",  # buy now
		})


class SieuToc(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Hoc Tieng Anh Sieu Toc",
			"discount_code": "SieuToc",
			# "paypal_ID": "BLAE96TWP7Z3G",
			"paypal_ID": "RFYJHXD4HRQWY",  # buy now
		})


class ThayNam(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Thay Nam Tieng Anh",
			"discount_code": "ThayNam",
			# "paypal_ID": "LK6R64STJARBS", #shopping cart
			"paypal_ID": "2V3RFXTJELSMC",  # buy now
			# 'bogo_display': "none !important;"
		})


class TriangleEnglish(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Triangle English",
			"discount_code": "TriangleEnglish",
			# "paypal_ID": "SBF69NPFGWCYY", #shopping cart
			"paypal_ID": "E3BF2TBL98D74",  # buy now
		})


class TuVung(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Tu Vung Cot Loi",
			"discount_code": "TVCL",
			"paypal_ID": "J9H3E9G6UHN9U",  # buy now
		})


class Wao(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "WAO",
			"discount_code": "WAO",
			# "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
			"paypal_ID": "RARHG84AYKU68",  # buy now
		})


class WeleVN(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "WELEVN",
			"discount_code": "WELEVN",
			"paypal_ID": "WKFM9FY7GPBHY",  # buy now
		})


class QuynhAnh(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Quynh Anh Vu",
			"discount_code": "hoclieumo",
			"paypal_ID": "DZKHJ7SD728H4",  # buy now
		})


# MISS LAN Templates (with 6-month, no 1-month


class BetterYou(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "BETTERYOU",
			# "bogo_display": "block !important",
			"discount_code": "BETTERYOU",
			# "offer_valid" : "14/07 - 23/07",
			# "offer_valid_en": "07/14 - 07/23",
			"paypal_ID": "WBKSMJGGJX8CA",  # automated payment@elsanow.io
			# "paypal_ID": "Z8NMNFZQK3K2L", #vu@elsanow.io, buynow
		})


class ChiNguyen(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Chi Nguyen",
			"discount_code": "ChiNguyen",
			# "paypal_ID": "H8S7UUJ67WH38",
			"paypal_ID": "EWYQ2FANK8MVQ",  # buy now
		})


class Cindy(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Cindy",
			"discount_code": "Cindy",
			# "paypal_ID": "3HZE5MVAYUPYN", #shopping cart
			"paypal_ID": "4SU3RQB97PNL8"
		})


class CongBui(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Cong Bui",
			"discount_code": "CongBui",
			# "paypal_ID": "9NMD73X335EPA", #shopping cart
			"paypal_ID": "CNZDNR9KSWM22",  # buy now
		})


class HaBac(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Ha Bac",
			"discount_code": "HABAC",
			"paypal_ID": "G8B84TLX97HS2",  # buy now
		})


class HaoTruong(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Hao Truong",
			"discount_code": "HaoTruong",
			# "paypal_ID": "K5QS4J2SZMZCJ",
			"paypal_ID": "6FW5PN42RY5PS",  # buy now
		})


class HienHo(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Hien Ho",
			"discount_code": "HienHo",
			"paypal_ID": "D63H7PGX5CWP",  # old account
		})


class HocTiengAnhNhanh(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Hoc Tieng Anh Nhanh",
			"discount_code": "dosuong",
			"paypal_ID": "AWKGQ3ELQR75A",  # old account
		})


class KevinKien(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Kevin Kien",
			"discount_code": "KevinKien",
			# "paypal_ID": "6VRYBU24T8T62", #shopping cart
			"paypal_ID": "TPVM4FVNN2KHE",  # buy now
		})


class LearnWithTom(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Learn With Tom",
			"discount_code": "LEARNWITHTOM",
			"paypal_ID": "CQZADFVXWB4HU",  # buy now
		})


class MaiLam(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
			"name": "Mai Lam",
			"discount_code": "mailam_bestforyou",
			"paypal_ID": "BSXRQ2WQ6G83L",  # buy now
		})


# class OnlineFriday(View):
# 	def get(self, request):
# 		return render(request, 'promo_campaigns/threeMemberships_template.html', {
# 		"name": "Elsa",
# 		"discount_code": "ElsaOF2017",
# 		"paypal_ID": "KFE4BW79CNENY"
# 		})


# class MSLiveStream(View):
# 	def get(self, request):
# 		return render(request, 'pages/livestream.html')


class VnStartUp(View):
    def get(self, request):
        return render(request, 'promo_campaigns/single_special_template.html', {
            'paypal_ID': 'DPRBABWD5EP5U',
            'offer_valid': "OFFER VALID FOR 11/11",
            'special_bogo_display': 'none !important;',
            'buy_lifetime_get_3_month_display': 'none !important;',
            'bogo_display': 'none !important;',
            'campaign_img': 'block !important'
        })


# inactive campaigns

# class DiscountWeek(View):
# 	def get(self, request):
# 		return render(request, 'pages/discountweek.html')

# class Student(View):
# 	def get(self, request):
# 		return render(request, 'pages/payment.html')

# class Discount(View):
# 	def get(self, request):
# 		return render(request, 'pages/discount.html')

# class LifetimeDiscount(View):
# 	def get(self, request):
# 		return render(request, 'pages/lifetimediscount.html')

# class SamsungVN(View):
# 	def get(self, request):
# 		return render(request, 'pages/samsungVN.html')

# class EllieTrangNgo(View):
# 	def get(self, request):
# 		return render(request, 'pages/EllieTrangNgo.html')



# Dan Hauer Templates (with 1-month, no 6-month)
# class DanHauer(View):
# 	def get(self, request):
# 		return render(request, 'pages/danHauer.html', {
# 		"name": "Dan Hauer",
# 		"discount_code": "DanHauer",
# 		"paypal_ID": "QV7Y7JSUVNRXE",
# 		'overlay_display': 'block !important',
# 		'special_bogo_display': 'none !important;',
# 		'buy_lifetime_get_3_month_display': 'none !important;',
# 		'bogo_display': "none !important;"
# 		})


class NhatNgheTinh(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
        # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        logger.info(
            "User visit affiliate page NhatNgheTinh from adset: {} - source: {} - campaign: {}".format(facebook_adset, source,
                                                                                                       campaign))
        return render(request, 'vn/new_index.html', {"facebook_adset": facebook_adset,
                                                     "source": source,
                                                     "campaign": campaign,
                                                     "lead_source": "thaygiaoThuong",
                                                     "discount_code": "TELVI"
                                                     })




class Ayni(View):
    def get(self, request):
        return render(request, 'promo_campaigns/japan_template_newprice.html', {
            "name": "AYNI",
            "discount_code": "AYNI",
            # "paypal_ID": "6VRYBU24T8T62", #shopping cart
            "paypal_ID": "2F66Y5PC32RPY",  # buy now
        })







class Huongmysheo(View):
    def get(self, request):
        return render(request, 'pages/huongmysheo.html', {
            "deal_name": "Huong Mysheo",
            "discount_code": "Huongmysheo",
            "paypal_ID": "CVZHBBDYYJXLE",  # old paypal account
        })







# different price


class VanTran(View):
    def get(self, request):
        return render(request, 'pages/vantran.html')


class JaxTina(View):
    def get(self, request):
        return render(request, 'pages/jaxtina.html', {
            "name": "Jaxtina",
            "discount_code": "jaxtina",
            # "paypal_ID": "ES6A8745HCP46" #shopping cart
            "paypal_ID": "SN8QHXS9SJRPS"  # buy now
        })



class Kinyuunikki(View):
    def get(self, request):
        return render(request, 'promo_campaigns/japan_template_newprice.html', {
            "name": "Kinyuunikki",
            "discount_code": "kinyuunikki",
            "bogo_display": "block",
            "offer_valid_en": "20/12/2019 - 05/01/2019",
            # "paypal_ID": "6VRYBU24T8T62", #shopping cart
            "paypal_ID": "ZSM9E76D27FYS",  # buy now
        })



# English Templates


class Choimirai(View):
    def get(self, request):
        return render(request, 'pages/choimirai.html', {
            "name": "The Choimirai Company",
            "discount_code": "Choimirai",
            # "paypal_ID": "VJGDJ9NH66Y76", # 10off button, shopping cart
            # "paypal_ID": "HM5EG6FMMJEU8" 	# regular button, shopping cart, payment@elanow.io
            "paypal_ID": "5F99H7SZ9EEJA",  # regular button, shopping cart, vu@elsanow.io
        })


class Mutsuo(View):
    def get(self, request):
        return render(request, 'promo_campaigns/special_jp_template.html', {
            'deal_name': "E-E-LEARNING",
            'discount_code': "EELEARNING",
            'paypal_code': "2TUDGGLRH44YE",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids()
        })


class Phil(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_chinese_template.html', {
            "name": "English Excellence",
            "buy_one_year_get_three_month": "none !important",
            "offer_valid": "5/28 - 06/03",
            "discount_code": "EE",
            # "paypal_ID": "ZYHCD4FJEUXUA", #shopping cart
            "paypal_ID": "Z8TNPR8APNG9G",  # buy now
            "influencer_logo_img": "EE-Logo"
        })


class Aesla(View):
    def get(self, request):
        return render(request, 'pages/aesla.html')


class BanCuaHa(View):
    def get(self, request):
        return render(request, 'pages/bancuaha.html')


class YolaCamp(View):
    def get(self, request):
        return render(request, 'pages/yola.html')


class AmericanAccentCourse(View):
    def get(self, request):
        return render(request, 'pages/AmericanAccentCourse.html')


class EnglishFluently(View):
    def get(self, request):
        return render(request, 'pages/speakEnglishFluently.html')

# url(r"^yolacamp$", influencer_views.YolaCamp.as_view(), name="yolacamp"),
# url(r"^vantran$", influencer_views.VanTran.as_view(), name="vantran"),
# url(r"^SamsungVN$", influencer_views.SamsungVN.as_view(), name="SamsungVN"),
# url(r"^mysheolivestream$", influencer_views.MSLiveStream.as_view(), name="mysheolivestream"),
# url(r"^huongmysheo$", influencer_views.Huongmysheo.as_view(), name="huongmysheo"),
# url(r"^jaxtina$", influencer_views.JaxTina.as_view(), name="jaxtina"),
# url(r"^freeshare$", influencer_views.FreeShare.as_view(), name="freeshare"),
# url(r"^EllieTrangNgo$", influencer_views.EllieTrangNgo.as_view(), name="EllieTrangNgo"),
# url(r"^epower$", influencer_views.EPower.as_view(), name="epower"),
# url(r"^danhauer$", influencer_views.DanHauer.as_view(), name="danhauer"),
# url(r"^bancuaha$", influencer_views.BanCuaHa.as_view(), name="bancuaha"),

# url(r"^elsasupersale$", promotion_views.SuperSale.as_view(), name="elsasupersale"),
# url(r"^singles-vn$", promotion_views.SinglesVN.as_view(), name="singles-vn"),
# url(r"^vietnamstartup$", promotion_views.VnStartUp.as_view(), name="vietnamstartup"),

class SinglesVN(View):
    def get(self, request):
        return render(request, 'promo_campaigns/single_special_vn_template.html', {
            'deal_name': "Just For You",
            'discount_code': "SINGLES",
            'paypal_code': "ZJS66949GZRGS",
            'special_bogo_display': 'none !important;',
            'buy_lifetime_get_3_month_display': 'none !important;',
            'bogo_display': 'none !important;',
            'campaign_img': 'block !important',
            'offer_valid_vn': "11/11",
        })



class SuperSale(View):
    def get(self, request):
        country = get_ip(request)
        if(country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
        elif(country == 'JP'):
            page_template = 'promo_campaigns/special_jp_template.html'
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Elsa Super Sale",
            'discount_code': "ElsaSuperSaleEN",
            'paypal_code': "J7JHVNTAFY4YS",
            'facebook_ids': facebook_ids()
        })


class Homev2JA(View):
    def get(self, request):
        return render(request, 'pages/v2/index.html', {"JA": "translate"})