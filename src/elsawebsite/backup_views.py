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
			# request.session["access_token"] = Payment.get_oauth_token()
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