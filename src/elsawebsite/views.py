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
# from urllib.parse import unquote

from boto3.dynamodb.conditions import Key, Attr
from oauth2client.service_account import ServiceAccountCredentials

from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from django.core.mail import EmailMultiAlternatives
from django.core.mail import send_mail
from django.shortcuts import render
from django.template.loader import get_template
from django.template import Context
from django.views.generic import TemplateView
from django.views import View

reader = GeoIP2(settings.GEOIP_PATH)

def _getIP(request):
	x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
	print("x_forwarded_for", x_forwarded_for)
	if x_forwarded_for:
		ip = x_forwarded_for.split(',')[0]
		# print('X_FORWARDED_FOR', ip)
	else:
		ip = request.META.get('REMOTE_ADDR')
		# print("REMOTE_ADDR", ip)
	try:
		if ip == '127.0.0.1':
			return('JP')
		else:
			response = reader.country(ip)
			# print('IP', ip)
			print('country_code & IP', ip, response['country_code'])
			return(response['country_code'])
	except ValueError:
		return('US')


def _facebookIds():
	facebook_ids = [100008323924434, 100005908800395, 100004280800176,
					100022093450858, 100020255105112, 100008096014534,
					100004996901005, 100010559449021, 100006702398079,
					100011655035871, 100014677876531, 100008961349328
					]
	return facebook_ids

###################### DISCOUNT CAMPAIGNS ######################################
class AppSpecialEN(View):
	def get(self, request):
		country = _getIP(request)
		if(country == 'VN'):
			return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
			'deal_name': "App Special",
			'discount_code': "APPSPECIAL",
			'paypal_code': "PUCPFPHZ3PNSN",
			'img_name': 'welcome.jpg',
			'card1_bg': '#f0adab',
			'card2_bg': '#fcd8d2',
			'special_bogo_display': 'none !important;',
			'buy_lifetime_get_3_month_display': 'none! important;',
			'buy_lifetime_get_1_year_display': 'none !important;',
			'bogo_display': 'none !important;',
			'campaign_img': 'none !important',
			'facebook_ids': _facebookIds()
			})
		else:
			return render(request, 'promo_campaigns/new_holiday_template.html', {
			'deal_name': "App Special",
			'discount_code': "APPSPECIAL",
			'congrats_msg': "Congratulations!",
			'img_name': 'welcome.jpg',
			'card1_bg': '#f0adab',
			'card2_bg': '#fcd8d2',
			# 'paypal_code': "FGT9QKYDQ3EV6" #sandbox
			'paypal_code': "PUCPFPHZ3PNSN",
			'offer_valid': "OFFER VALID FOR 48 HOURS",
			'special_bogo_display': 'none !important;',
			'buy_lifetime_get_3_month_display': 'none! important;',
			'buy_lifetime_get_1_year_display': 'none !important;',
			'bogo_display': 'none !important;',
			'campaign_img': 'none !important',
			'facebook_ids': _facebookIds()
			})

class AppSpecialVN(View):
	def get(self, request):
		return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
		'deal_name': "App Special",
		'discount_code': "APPSPECIAL",
		# 'paypal_code': "FGT9QKYDQ3EV6", #sandbox
		'paypal_code': "PUCPFPHZ3PNSN",
		'img_name': 'welcome.jpg',
		'card1_bg': '#f0adab',
		'card2_bg': '#fcd8d2',
		'special_bogo_display': 'none !important;',
		'buy_lifetime_get_3_month_display': 'none! important;',
		'buy_lifetime_get_1_year_display': 'none !important;',
		'bogo_display': 'none !important;',
		'campaign_img': 'none !important',
		'facebook_ids': _facebookIds()
		})

class CEOSpecialEN(View):
	def get(self, request):
		country = _getIP(request)
		if(country == 'VN'):
			return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
			'deal_name': "VIP",
			'discount_code': "CEO_GIFT",
			'img_name': 'holiday-special.jpg',
			'card1_bg': "#e7ce4f",
			'card2_bg': "#85d7d9",
			'paypal_code': "LEQW3MNX89J2U",
			'special_bogo_display': 'none !important;',
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display' : 'block !important',
			'bogo_display': 'none !important;',
			'campaign_img': 'none !important',
			'facebook_ids': _facebookIds()
			})
		else:
			return render(request, 'promo_campaigns/new_holiday_template.html', {
			'deal_name': "VIP",
			'discount_code': "CEO_GIFT",
			'img_name': 'holiday-special.jpg',
			'congrats_msg': "Congratulations!",
			'card1_bg': "#e7ce4f",
			'card2_bg': "#85d7d9",
			'paypal_code': "LEQW3MNX89J2U",
			'offer_valid': "OFFER VALID FOR 48 HOURS",
			'special_bogo_display': 'none !important;',
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display' : 'block !important',
			'bogo_display': 'none !important;',
			'campaign_img': 'none !important',
			'facebook_ids': _facebookIds()
			})

class CEOSpecialVN(View):
	def get(self, request):
		return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
		'deal_name': "VIP",
		'discount_code': "CEO_GIFT",
		'paypal_code': "LEQW3MNX89J2U",
		'card1_bg': "#e7ce4f",
		'img_name': 'holiday-special.jpg',
		'card2_bg': "#85d7d9",
		'special_bogo_display': 'none !important;',
		'buy_lifetime_get_3_month_display': 'none !important;',
		'buy_lifetime_get_1_year_display' : 'block !important',
		'bogo_display': 'none !important;',
		'campaign_img': 'none !important',
		'facebook_ids': _facebookIds()
		})

class Day7SpecialEN(View):
	def get(self, request):
		country = _getIP(request)
		if(country == 'VN'):
			return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
			'deal_name': "Day 7",
			'discount_code': "Day7",
			'paypal_code': "D45K8Z8WEAZ3W",
			'img_name': 'holiday-special.jpg',
			'card1_bg': "#e7ce4f",
			'card2_bg': "#85d7d9",
			'special_bogo_display': 'none !important;',
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display' : 'none !important',
			'bogo_display': 'none !important;',
			'campaign_img': 'none !important',
			'facebook_ids': _facebookIds()
			})
		else:
			return render(request, 'promo_campaigns/new_holiday_template.html', {
			'deal_name': "Day 7 Special",
			'discount_code': "Day7",
			'congrats_msg': "Congratulations!",
			'img_name': 'holiday-special.jpg',
			'card1_bg': "#e7ce4f",
			'card2_bg': "#85d7d9",
			'paypal_code': "D45K8Z8WEAZ3W",
			'special_bogo_display': 'none !important;',
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display' : 'none !important',
			'bogo_display': 'none !important;',
			'campaign_img': 'none !important',
			'facebook_ids': _facebookIds()
			})

class Day7SpecialVN(View):
	def get(self, request):
		return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
		'deal_name': "Day 7",
		'discount_code': "Day7",
		'paypal_code': "D45K8Z8WEAZ3W",
		'img_name': 'holiday-special.jpg',
		'card1_bg': "#e7ce4f",
		'card2_bg': "#85d7d9",
		'special_bogo_display': 'none !important;',
		'buy_lifetime_get_3_month_display': 'none !important;',
		'buy_lifetime_get_1_year_display' : 'none !important',
		'bogo_display': 'none !important;',
		'campaign_img': 'none !important',
		'facebook_ids': _facebookIds()
		})

class EmailSpecialEN(View):
	def get(self, request):
		country = _getIP(request)
		if(country == 'VN'):
			return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
			'deal_name': "Email Special",
			'discount_code': "EMAILSPECIAL",
			'paypal_code': "2W5EKE7QHVTJC",
			'card1_bg': '#f0adab',
			'card2_bg': '#fcd8d2',
			'img_name': 'welcome.jpg',
			'special_bogo_display': 'none !important;',
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display': 'none !important;',
			'bogo_display': 'none !important;',
			'facebook_ids': _facebookIds()
			})
		else:
			return render(request, 'promo_campaigns/new_holiday_template.html', {
			'deal_name': "Email Special",
			'img_name': 'welcome.jpg',
			'discount_code': "EMAILSPECIAL",
			'card1_bg': '#f0adab',
			'card2_bg': '#fcd8d2',
			'paypal_code': "2W5EKE7QHVTJC",
			'offer_valid': "OFFER VALID UNTIL 5/5",
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display': 'none !important;',
			'facebook_ids': _facebookIds()
			# 'campaign_img': 'block !important'
			})

class EmailSpecialVN(View):
	def get(self, request):
		return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
		'deal_name': "Email Special",
		'discount_code': "EMAILSPECIAL",
		'paypal_code': "2W5EKE7QHVTJC",
		'card1_bg': '#f0adab',
		'card2_bg': '#fcd8d2',
		'img_name': 'welcome.jpg',
		'facebook_ids': _facebookIds()
		})

class EPower(View):
	def get(self, request):
		return render(request, 'pages/epower.html', {
		'deal_name': "E-Power",
		'discount_code': "E-Power",
		'paypal_ID': "WN65U5JL597G2"
	})

class FacebookEN(View):
	def get(self, request):
		country = _getIP(request)
		if(country == 'VN'):
			return render(request, 'promo_campaigns/facebook_vn_template.html', {
			'deal_name': "Facebook",
			'img_name': 'holiday-special.jpg',
			'discount_code': "FacebookSpecial",
			'pixel_id': '212966222830033',
			# 'offer_valid': '04/24 - 05/05',
			'card1_bg': '#fe6b23',
			'card2_bg': '#ff7121d4',
			'paypal_code': "USREVDKDKHTP4",
			'offer_valid': "OFFER VALID FOR 48 HOURS",
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display': 'none !important;',
			'facebook_ids': _facebookIds()
			})
		else:
			return render(request, 'promo_campaigns/facebook_template.html', {
			'deal_name': "Facebook",
			'img_name': 'holiday-special.jpg',
			'discount_code': "FacebookSpecial",
			'pixel_id': '362980334109075',
			# 'offer_valid': '04/24 - 05/05',
			'card1_bg': '#fe6b23',
			'card2_bg': '#ff7121d4',
			'paypal_code': "USREVDKDKHTP4",
			'offer_valid': "OFFER VALID FOR 48 HOURS",
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display': 'none !important;',
			'facebook_ids': _facebookIds()
			})

class FacebookVN(View):
	def get(self, request):
		return render(request, 'promo_campaigns/facebook_vn_template.html', {
		'deal_name': "Facebook",
		'img_name': 'holiday-special.jpg',
		'discount_code': "FacebookSpecial",
		'pixel_id': '212966222830033',
		# 'offer_valid': '04/24 - 05/05',
		'card1_bg': '#fe6b23',
		'card2_bg': '#ff7121d4',
		'paypal_code': "USREVDKDKHTP4",
		'offer_valid': "OFFER VALID FOR 48 HOURS",
		'buy_lifetime_get_3_month_display': 'none !important;',
		'buy_lifetime_get_1_year_display': 'none !important;',
		'facebook_ids': _facebookIds()
		})

class HolidaySpecial(View):
	def get(self, request):
		country = _getIP(request)
		if(country == 'VN'):
			return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
			'img_name': 'holiday-special.jpg',
			'deal_name': "Holiday Special",
			'discount_code': "HolidaySpecial",
			'paypal_code': "UYLT2LMLEB4XQ",
			'offer_valid': '24/04 - 05/05',
			'card1_bg': '#f0adab',
			'card2_bg': '#fcd8d2',
			'special_bogo_display': 'none !important;',
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display': 'none !important;',
			'bogo_display': 'none !important;',
			'facebook_ids': _facebookIds()
			# 'campaign_img': 'block !important'
			})
		else:
			return render(request, 'promo_campaigns/new_holiday_template.html', {
			'deal_name': "Holiday Special",
			'img_name': 'holiday-special.jpg',
			'discount_code': "HolidaySpecial",
			'offer_valid': '04/24 - 05/05',
			'card1_bg': '#f0adab',
			'card2_bg': '#fcd8d2',
			'paypal_code': "UYLT2LMLEB4XQ",
			'offer_valid': "OFFER VALID FOR 48 HOURS",
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display': 'none !important;',
			'facebook_ids': _facebookIds()
			# 'campaign_img': 'block !important'
			})

class HolidaySpecialVN(View):
	def get(self, request):
		return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
		'deal_name': "Holiday Special",
		'discount_code': "HolidaySpecial",
		'paypal_code': "UYLT2LMLEB4XQ",
		'card1_bg': '#f0adab',
		'card2_bg': '#fcd8d2',
		'offer_valid': '24/04 - 05/05',
		'img_name': 'holiday-special.jpg',
		'special_bogo_display': 'none !important;',
		'buy_lifetime_get_3_month_display': 'none !important;',
		'buy_lifetime_get_1_year_display': 'none !important;',
		'bogo_display': 'none !important;',
		'facebook_ids': _facebookIds()
		})

class Singles(View):
	def get(self, request):
		return render(request, 'promo_campaigns/single_special_template.html', {
		'deal_name': "Just For You",
		'discount_code': "SINGLES",
		'paypal_code': "ZJS66949GZRGS",
		'offer_valid': "OFFER VALID FOR 11/11",
		'special_bogo_display': 'none !important;',
		'buy_lifetime_get_3_month_display': 'none !important;',
		'bogo_display': 'none !important;',
		'campaign_img': 'block !important'
		})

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


class SpecialOffer(View):
	def get(self, request):
		return render(request, 'promo_campaigns/holidayspecial_template.html', {
		'deal_name': "Just For You",
		'discount_code': "SPECIALOFFER",
		'congrats_msg': "Congratulations!",
		'paypal_code': "ZHG5GCLX5CG54",
		'offer_valid': "OFFER VALID FOR 48 HOURS",
		'special_bogo_display': 'none !important;',
		'buy_lifetime_get_3_month_display': 'none !important;',
		'bogo_display': 'none !important;',
		'campaign_img': 'none !important'
		})

class SuperSale(View):
	def get(self, request):
		country = _getIP(request)
		if(country == 'VN'):
			return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
				'img_name': 'holiday-special.jpg',
				'deal_name': "Elsa Super Sale",
				'discount_code': "ElsaSuperSale",
				'paypal_code': "J7JHVNTAFY4YS",
				'offer_valid': '24/04 - 05/05',
				'card1_bg': '#f0adab',
				'card2_bg': '#fcd8d2',
				'special_bogo_display': 'none !important;',
				'buy_lifetime_get_3_month_display': 'none !important;',
				'buy_lifetime_get_1_year_display': 'none !important;',
				'bogo_display': 'none !important;',
				'facebook_ids': _facebookIds()
			})
		else:
			return render(request, 'promo_campaigns/new_holiday_template.html', {
				'img_name': 'holiday-special.jpg',
				'deal_name': "Elsa Super Sale",
				'discount_code': "ElsaSuperSale",
				'paypal_code': "J7JHVNTAFY4YS",
				'offer_valid': '24/04 - 05/05',
				'card1_bg': '#f0adab',
				'card2_bg': '#fcd8d2',
				'special_bogo_display': 'none !important;',
				'buy_lifetime_get_3_month_display': 'none !important;',
				'buy_lifetime_get_1_year_display': 'none !important;',
				'bogo_display': 'none !important;',
				'facebook_ids': _facebookIds()
			})

class SuperSaleVN(View):
	def get(self, request):
		return render(request, 'promo_campaigns/new_holiday_vn_template.html', {
			'img_name': 'holiday-special.jpg',
			'deal_name': "Elsa Super Sale",
			'discount_code': "ElsaSuperSale",
			'paypal_code': "J7JHVNTAFY4YS",
			'offer_valid': '24/04 - 05/05',
			'card1_bg': '#f0adab',
			'card2_bg': '#fcd8d2',
			'special_bogo_display': 'none !important;',
			'buy_lifetime_get_3_month_display': 'none !important;',
			'buy_lifetime_get_1_year_display': 'none !important;',
			'bogo_display': 'none !important;',
			'facebook_ids': _facebookIds()
		})

class WelcomeSpecialEN(View):
	def get(self, request):
		return render(request, 'promo_campaigns/new_holiday_template.html', {
		'deal_name': "Welcome",
		'img_name': 'welcome.jpg',
		'discount_code': "WelcomeSpecial",
		'offer_valid': 'FOR 48 HOURS',
		'paypal_code': "87BYPUDQQW4H2",
		'card1_bg': '#f0adab',
		'card2_bg': '#fcd8d2',
		'facebook_ids': _facebookIds()
		# 'special_bogo_display': 'none !important;',
		# 'buy_lifetime_get_3_month_display': 'block ! important;',
		# 'buy_lifetime_get_1_year_display': 'none !important;',
		# 'bogo_display': 'none !important;',
		# 'campaign_img': 'none !important'
		})

###################### END DISCOUNT CAMPAIGNS ############g##########################


# JOBS PAGES
class FullStack(View):
	def get(self, request):
		return render(request, 'jobs/fullstack.html')

class IOS(View):
	def get(self, request):
		return render(request, 'jobs/ios.html')

class IntegrationAndroid(View):
	def get(self, request):
		return render(request, 'jobs/integration_android.html')

class IntegrationBackend(View):
	def get(self, request):
		return render(request, 'jobs/integration_backend.html')

class JuniorBackend(View):
	def get(self, request):
		return render(request, 'jobs/junior_backend.html')

class JuniorFrontend(View):
	def get(self, request):
		return render(request, 'jobs/junior_frontend.html')

class SeniorDesigner(View):
	def get(self, request):
		return render(request, 'jobs/senior_designer.html')

class SeniorIOS(View):
	def get(self, request):
		return render(request, 'jobs/senior-ios.html')

class SP(View):
	def get(self, request):
		return render(request, 'jobs/sp.html')

class SSP(View):
	def get(self, request):
		return render(request, 'jobs/ssp.html')

class VP(View):
	def get(self, request):
		return render(request, 'jobs/vp-engineer.html')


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

class BacDuong(View):
	def get(self, request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "Bac Duong",
		"discount_code": "BacDuong",
		"paypal_ID": "F6G98ETB3NW66", #shopping cart
		"paypal_ID": "AH83J62JZMZHQ", #buy now
		})

class CoQuynh(View):
	def get(self, request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "Co Quynh",
		"discount_code": "CoQuynh",
		"paypal_ID": "LWETPJ4BUKGCW", #shopping cart
		"paypal_ID": "SFAP8SWFGBNBG", #buy now
		})

class FptDay(View):
	def get(self, request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "Elsa",
		"discount_code": "FPTDAY",
		"paypal_ID": "EWHE95J5VH9NY", #shopping cart
		"paypal_ID": "7R5YZNCS796RL", #buy now
		})

class HoaVan(View):
	def get(self, request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "Hoa Van",
		"discount_code": "HoaVan",
		# "paypal_ID": "WDNRXMJ47U4T2", #shopping cart
		"paypal_ID": "6UWD9Y2KZGCEE", #buy now
		})

class Huongmysheo(View):
	def get(self, request):
		return render(request, 'pages/huongmysheo.html', {
		"deal_name": "Huong Mysheo",
		"discount_code": "Huongmysheo",
		"paypal_ID": "CVZHBBDYYJXLE", #old paypal account
		})

class IELTS(View):
	def get(self ,request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "TU HOC IELTS 9.0",
		"offer_valid": " 20/07 - 08/08",
		"offer_valid_en": "07/20 - 08/08",
		"congrats_msg": "Congratulations!",
		"discount_code": "IELTS",
		"paypal_ID": "MJ6GRNQ4RR6K6", #automated buy nowx at payment@elsanow.io
		# "paypal_ID": "3F3CXWSRQ52RW", #id for vu@elsanow.io account
		# "paypal_ID": "LMC4T7J8CWRYC", #id for payment@elsanow.io account, shopping cart
		# "paypal_ID": "EPU6N7CLW9AV6", #payment@elsanow.io, buy now
		"vn_congrats_message": "none !important",
		"bogo_display" : "block !important"
		})

class KennyN(View):
	def get(self ,request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "Kenny N",
		"discount_code": "KennyN",
		# "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
		"paypal_ID": "NGSTJXJTHSLQC", #buy now
		})

class MoonESL(View):
	def get(self, request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "Moon ESL",
		"discount_code": "MoonESL",
		# "paypal_ID": "EHSNW95MCPGG2", #shopping cart
		"paypal_ID": "7TXDFAHVWWN3S", #buy now
		})

class SieuToc(View):
	def get(self, request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "Hoc Tieng Anh Sieu Toc",
		"discount_code": "SieuToc",
		# "paypal_ID": "BLAE96TWP7Z3G",
		"paypal_ID": "RFYJHXD4HRQWY", #buy now
		})

class ThayNam(View):
	def get(self, request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "Thay Nam Tieng Anh",
		"discount_code": "ThayNam",
		# "paypal_ID": "LK6R64STJARBS", #shopping cart
		"paypal_ID": "2V3RFXTJELSMC", #buy now
		# 'bogo_display': "none !important;"
		})

class TriangleEnglish(View):
	def get(self, request):
		return render(request, 'pages/danHauer_template.html', {
		"name": "Triangle English",
		"discount_code": "TriangleEnglish",
		# "paypal_ID": "SBF69NPFGWCYY", #shopping cart
		"paypal_ID": "E3BF2TBL98D74", #buy now
		})

class TuVung(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Hoc Tu Vung Cot Loi",
		"discount_code": "Hoc Tu Vung Cot Loi",
		# "paypal_ID": "E286NFELMJ89C", #shopping cart
		"paypal_ID": "J9H3E9G6UHN9U", #buy now
		})

#different price
class VanTran(View):
	def get(self, request):
		return render(request, 'pages/vantran.html')

#MISS LAN Templates (with 6-month, no 1-month
class BetterYou(View):
	def get(self,request):
		return render(request, 'pages/misslan_template.html', {
		"name": "BETTERYOU",
		# "bogo_display": "block !important",
		"discount_code": "BETTERYOU",
		# "offer_valid" : "14/07 - 23/07",
		# "offer_valid_en": "07/14 - 07/23",
		"paypal_ID": "WBKSMJGGJX8CA", #automated payment@elsanow.io
		# "paypal_ID": "Z8NMNFZQK3K2L", #vu@elsanow.io, buynow
		})

class ChiNguyen(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Chi Nguyen",
		"discount_code": "ChiNguyen",
		# "paypal_ID": "H8S7UUJ67WH38",
		"paypal_ID": "EWYQ2FANK8MVQ", #buy now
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
		"paypal_ID": "CNZDNR9KSWM22", #buy now
		})

class HaoTruong(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Hao Truong",
		"discount_code": "HaoTruong",
		# "paypal_ID": "K5QS4J2SZMZCJ",
		"paypal_ID": "6FW5PN42RY5PS", #buy now
		})

class HienHo(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Hien Ho",
		"discount_code": "HienHo",
		"paypal_ID": "D63H7PGX5CWP", #old account
		})

class JaxTina(View):
	def get(self, request):
		return render(request, 'pages/jaxtina.html', {
		"name": "Jaxtina",
		"discount_code": "jaxtina",
		# "paypal_ID": "ES6A8745HCP46" #shopping cart
		"paypal_ID": "SN8QHXS9SJRPS" #buy now
		})

class KevinKien(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Kevin Kien",
		"discount_code": "KevinKien",
		# "paypal_ID": "6VRYBU24T8T62", #shopping cart
		"paypal_ID": "TPVM4FVNN2KHE", #buy now
		})

class Kinyuunikki(View):
	def get(self, request):
		return render(request, 'promo_campaigns/english_template.html', {
		"name": "Kinyuunikki",
		"discount_code": "kinyuunikki",
		# "paypal_ID": "6VRYBU24T8T62", #shopping cart
		"paypal_ID": "ZSM9E76D27FYS", #buy now
		})

class MaiLam(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Mai Lam",
		"discount_code": "mailam_bestforyou" ,
		"paypal_ID": "BSXRQ2WQ6G83L", #buy now
		})

class MissLan(View):
	def get(self ,request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Miss Lan",
		"discount_code": "talk2misslan",
		# "paypal_ID": "QSWC72MNENPWA", #shopping cart
		"paypal_ID": "8JUX86JK3X932", #buy now
		})

class MyNguyen(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "My Nguyen",
		"discount_code": "MyNguyen",
		# "paypal_ID": "J7A77H2MD7ZZ8",
		"paypal_ID": "XWUEBGJYU8DYQ", #buy now
		})

class NhiTran(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Nhi Tran",
		"discount_code": "NhiTran",
		# "paypal_ID": "5X7984NERRZ22", #shopping cart
		"paypal_ID": "ARB3H3KWRXW9E", #buy now
		})

class NoiChuan(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Tu Hoc Noi Chuan Giong My",
		"discount_code": "tu-hoc-noi-chuan-giong-my",
		# "paypal_ID": "3G9PT3J9N53DU", #shopping cart
		"paypal_ID": "TBULNHTDUBQ92", #buy now
		})

class OpenM(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "OPENM",
		"discount_code": "OPENM",
		"paypal_ID": "D8FZJ5KRZ98QG", #vu@elsanow.io
		})

class PhatNguyen(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "PHAT NGUYEN",
		"discount_code": "PHATNGUYEN",
		"paypal_ID": "R2Y3J8N27DCDC",
		})

class SeanLaurence(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Sean Laurence",
		"discount_code": "laurence.sean",
		# "paypal_ID": "TVE9U9UGTAMUU", #shopping cart
		"paypal_ID": "F89UBURUPW9B8", #buy now
		})

class ThaiDinh(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Thai Dinh",
		"discount_code": "ThaiDinh",
		# "paypal_ID": "AQB7CJK99ANPL", #shopping cart
		"paypal_ID": "9GUGN5LFR93GA", #buy now

		})

class ThanhLam(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Thanh Lam",
		"discount_code": "ThanhLam",
		# "paypal_ID": "MT78WZU2Z63C8", #shopping cart
		"paypal_ID": "ARB3H3KWRXW9E", #buy now
		})

class TrangDang(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Trang Dang",
		"discount_code": "TrangDang",
		# "paypal_ID": "KZJBS9LPKUFUG", #add to cart
		"paypal_ID": "AHWZNSJZM7EY8", #buy now
		})

class Willielts(View):
	def get(self, request):
		return render(request, 'pages/misslan_template.html', {
		"name": "Will IELTS",
		"discount_code": "willielts",
		# "paypal_ID": "HFPSGEK5XCTG2", #shopping cart
		"paypal_ID": "SAL9TQAE98Y4J", #buy now
		})

class Vacc(View):
	def get(self,request):
		return render(request, 'pages/misslan_template.html', {
		"name": "VACC2017",
		"discount_code": "VACC2017",
		# "paypal_ID": "6LKUCWGRJFHUU", #shopping cart
		"paypal_ID": "KTN2WAY2AKUSQ", #buy now
		})

class UCAN(View):
	def get(self ,request):
		return render(request, 'pages/misslan_template.html', {
		"name": "UCAN",
		"discount_code": "UCAN",
		# "paypal_ID": "8D7XNDNMAZGNY", #shopping cart
		"paypal_ID": "KG4ANL29YBQSU", #buy now
		})

# English Templates
class Choimirai(View):
	def get(self, request):
		return render(request, 'pages/choimirai.html', {
		"name": "The Choimirai Company",
		"discount_code": "Choimirai",
		# "paypal_ID": "VJGDJ9NH66Y76", # 10off button, shopping cart
		# "paypal_ID": "HM5EG6FMMJEU8" 	# regular button, shopping cart, payment@elanow.io
		"paypal_ID": "5F99H7SZ9EEJA", #regular button, shopping cart, vu@elsanow.io
		})

class MakeEasierYourLearning(View):
	def get(self, request):
		return render(request, 'promo_campaigns/english_template.html', {
		"name": "Make Easier Your Learning",
		"discount_code": "makeeasieryourlearning",
		# "paypal_ID": "XEQBKYSNMDYB4", #shopping cart
		"paypal_ID": "8XP2P3H4A6M2J", #buy now
		})

class NikPeachey(View):
	def get(self, request):
		return render(request, 'promo_campaigns/english_template.html', {
		"name": "Nik Peachey",
		"discount_code": "NikPeachey",
		# "paypal_ID": "8U2ZCGL62A68E", #shopping cart
		"paypal_ID": "Q272QVEGQ8SB8", #buy now
		})

class Phil(View):
	def get(self, request):
		return render(request, 'promo_campaigns/english_chinese_template.html', {
		"name": "English Excellence",
		"buy_one_year_get_three_month": "none !important",
		"offer_valid": "5/28 - 06/03",
		"discount_code": "EE",
		# "paypal_ID": "ZYHCD4FJEUXUA", #shopping cart
		"paypal_ID": "Z8TNPR8APNG9G", #buy now
		"influencer_logo_img": "EE-Logo"
		})

class ToFluency(View):
	def get(self, request):
		return render(request, 'promo_campaigns/english_template.html', {
		"name": "To Fluency",
		"discount_code": "TOFLUENCY",
		# "paypal_ID": "TGU93G5JKFUGC", #shopping cart
		"paypal_ID": "453CPF69MB5WS", #buy now
		})

class Aesla(View):
	def get(self, request):
		return render(request, 'pages/aesla.html')

class BanCuaHa(View):
	def get(self, request):
		return render(request, 'pages/bancuaha.html')

# class OnlineFriday(View):
# 	def get(self, request):
# 		return render(request, 'promo_campaigns/threeMemberships_template.html', {
# 		"name": "Elsa",
# 		"discount_code": "ElsaOF2017",
# 		"paypal_ID": "KFE4BW79CNENY"
# 		})

class YolaCamp(View):
	def get(self,request):
		return render(request, 'pages/yola.html')

# class MSLiveStream(View):
# 	def get(self, request):
# 		return render(request, 'pages/livestream.html')

class AmericanAccentCourse(View):
	def get(self, request):
		return render(request, 'pages/AmericanAccentCourse.html')

class EnglishFluently(View):
	def get(self, request):
		return render(request, 'pages/speakEnglishFluently.html')

class GoogleSearch(View):
	def get(self, request):
		return render(request, 'pages/googlec7e62fe3a5ce64c9.html')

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

class ElsaVN(View):
	def get(self, request):
		# return render(request, 'pages/vn-index.html')
		return render(request, 'vn/payindex.html', {
		'paypal_ID': '2PJCQ3AV6RLFA',
		# 'membership': 'lifetime_membership'
		})

# class ElsaVN20OFF(View):
# 	def get(self, request):
# 		# return render(request, 'pages/vn-index.html')
# 		return render(request, 'vn/index-special.html', {
# 		'paypal_ID': 'KW5CUZ7LWZ6L6',
# 		'lifetime_display': 'none !important',
# 		'twentyoff_display': 'block !important',
# 		'three_month_free_display': 'none !important',
# 		'twenty_off': 'on',
# 		'price': '553.000',
# 		'membership': 'one_year_credit'
# 		})
#
# class ElsaVN3MFREE(View):
# 	def get(self, request):
# 		# return render(request, 'pages/vn-index.html')
# 		return render(request, 'vn/index-special.html', {
# 		'paypal_ID': 'PAGZU9XJA6HKY',
# 		'lifetime_display': 'none !important',
# 		'twentyoff_display': 'none !important',
# 		'three_month_free_display': 'block !important',
# 		'free_3M': 'on',
# 		'price': '691.000',
# 		'membership': 'one_year_credit'
# 		})

#inactive campaigns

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

class About(View):
	def get(self, request):
		return render(request, 'pages/about.html')

class Contact(View):
	def get(self, request):
		return render(request, 'pages/contact.html')

class ContactVN(View):
	def get(self, request):
		return render(request, 'pages/contact-vn.html')

class GoogleVerify(View):
	def get(self, request):
		return render(request, 'pages/googlec54ae7914c848522.html')

#END STATIC PAGES
class Payment(View):
	def get(self, request):
		# print("request.GET", request.GET)
		discount = request.GET.get('discount')
		email = request.GET.get('email')
		membership = request.GET.get('membership')
		name = request.GET.get('name')
		paypal_ID = '2PJCQ3AV6RLFA'

		# subject = 'New Form Submission from ELSA VN'
		# message = 'New submission from user ' + email + ' on telemarketing page.'
		# from_email = settings.EMAIL_HOST_USER
		# to_list = ['anh.nguyen@elsanow.io', 'sales@elsanow.io', 'xanh@elsanow.io']
		# response = send_mail(subject, message, from_email, to_list, fail_silently=True)
		return render(request, 'vn/telemarketing.html',
		{
			'complete_signup': 'yes',
			'discount': discount,
			'paypal_ID': paypal_ID,
			'membership': membership
		})

	def post(self, request):
		print("request.POST", request.POST)
		email = request.POST.get('email')
		membership = request.POST.get('membership')
		name = request.POST.get('name')
		phone = request.POST.get('phone')
		paypal_ID = '2PJCQ3AV6RLFA'

		return render(request, 'vn/pay_now.html',
		{
			'paypal_ID' : paypal_ID,
			'membership': membership,
			'name': name,
			'email': email,
			'phone': phone,
		})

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
		print("Body: ", body)
		print("Headers: ", headers)
		print("Response: ", response.status_code)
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
		else:
			plaintext = get_template('emails/voucher-en.txt')
			htmly = get_template('emails/voucher-en.html')

		d = Context({ 'name': name, 'voucher_list': voucher_list, 'discount_code':discount_code, 'customer_email': to_email})
		subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
		to_list = ['vien@elsanow.io', to_email]
		text_content = plaintext.render(d)
		html_content = htmly.render(d)
		msg = EmailMultiAlternatives(subject, text_content, from_email, to_list)
		msg.attach_alternative(html_content, "text/html")
		msg.send()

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
		print("Dynamo DB Query response", response)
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
		print("country code / page template used: ", country, page_template)

		sandbox_url = "https://www.sandbox.paypal.com/cgi-bin/webscr"
		url = "https://www.paypal.com/cgi-bin/webscr"
		tx = request.GET.get('tx')
		amt = request.GET.get('amt')
		discount_code = request.GET.get('item_number')
		sandbox_identity_token = "4VqUtHzj2Y4EsXXnfy1y2QNfq0zmIjgEU8_kSzHAL24y94CJruPYKSiwJ8q"
		identity_token = "nTrjlVA_ckSKqLWSpmbovM41zikLUhjzglf4m1naet9GAwauc8HNsTKCEeC"
		cmd = "_notify-synch"
		body = {"cmd": cmd, "tx": tx, "at": identity_token}
		voucher_created = self.check_voucher_created(tx)
		print("Voucher Created?", voucher_created)
		print("Current Transaction ID", tx)

		# post transaction ID to paypal url to get transaction details
		paypal_response = requests.post(url, body)

		#split response line by line
		fields = paypal_response.text.split('\n')

		print("paypal_response status code", paypal_response.status_code)
		transaction_status = fields[0]
		print("Get Transaction Status", transaction_status)

		if(transaction_status == 'SUCCESS'):
			#convert response string to dict to extract fields
			transaction_fields = dict()
			for field in fields[1:(len(fields)-1)]:
				details = field.split('=')
				print("details", details)
				transaction_fields[details[0]] = details[1]
			print("transaction_fields", transaction_fields)
			# print("transaction_fields", transaction_fields)

			#extract transaction fields
			membership = transaction_fields['option_selection1'] #only works with buy now button, not with shopping cart
			first_name = transaction_fields['first_name']
			last_name = transaction_fields['last_name']
			name = (first_name + ' ' + last_name).replace('+', ' ')
			customer_email = transaction_fields['payer_email'].replace('%40', '@')
			amt = float(transaction_fields['mc_gross'])
			quantity = transaction_fields['quantity']
			discount_percent = self.get_discount_percent(str(membership), float(amt))
			prefix = str(membership).upper() + str(discount_code)
			voucher_json_1 = self.get_voucher_json(membership, quantity, discount_percent, prefix, amt)
			if ( str(membership) == 'lifetime_membership' or str(membership) == 'one_year_credit'):
				print("membership lifetime or one year", membership)
				if(str(membership) == 'lifetime_membership'):
					prefix = "1_YEAR_CREDIT" + str(discount_code)
					voucher_json_2 = self.get_voucher_json("one_year_credit", 1, .01, prefix, 0)
				elif(str(membership) == 'one_year_credit'):
					prefix = "3_MONTH_CREDIT" + str(discount_code)
					voucher_json_2 = self.get_voucher_json("three_months_credit", 1, .01, prefix, 0)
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
				print("membership 6month or 3 month", membership)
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
		print("Body: ", body)
		print("Headers: ", headers)
		print("Response: ", response.status_code)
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
		print("Country: ", country)
		if(country == 'VN'):
			plaintext = get_template('emails/voucher-vn.txt')
			htmly = get_template('emails/voucher-vn.html')
		elif(country == 'JP'):
			plaintext = get_template('emails/voucher-jp.txt')
			htmly = get_template('emails/voucher-jp.html')
		else:
			plaintext = get_template('emails/voucher-en.txt')
			htmly = get_template('emails/voucher-en.html')
		d = Context({ 'name': name, 'voucher_list': voucher_list, 'discount_code':discount_code, 'customer_email': to_email})
		subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
		to_list = ['vien@elsanow.io', to_email]
		text_content = plaintext.render(d)
		html_content = htmly.render(d)
		msg = EmailMultiAlternatives(subject, text_content, from_email, to_list)
		msg.attach_alternative(html_content, "text/html")
		msg.send()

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
			row = [tx, membership, discount_percent, discount_code, voucher, customer_email, formatted_date]
			sheet.insert_row(row, 2)

	def get_voucher_list(self, tx):
		voucher_list = []
		table = self.get_dynamodb_table()
		response = table.query(
			KeyConditionExpression=Key('Transaction_ID').eq(tx)
		)
		print("Dynamo DB Query response", response)
		for i in range (0, response['Count']):
			voucher_list.append(response['Items'][0]['voucher'])

		return voucher_list

	def get(self, request):
		country = _getIP(request)
		if(country == 'VN'):
			page_template = 'pages/paypal-vn.html'
		elif(country == 'JP'):
			page_template = 'pages/paypal-jp.html'
		else:
			page_template = 'pages/paypal.html'
		print("country code / page template used: ", country, page_template)

		url = "https://www.paypal.com/cgi-bin/webscr"
		sandbox_url = "https://www.sandbox.paypal.com/cgi-bin/webscr"
		tx = request.GET.get('tx')
		amt = request.GET.get('amt')
		discount_code = request.GET.get('item_number')
		sandbox_identity_token = "4VqUtHzj2Y4EsXXnfy1y2QNfq0zmIjgEU8_kSzHAL24y94CJruPYKSiwJ8q"
		identity_token = "nTrjlVA_ckSKqLWSpmbovM41zikLUhjzglf4m1naet9GAwauc8HNsTKCEeC"
		cmd = "_notify-synch"
		body = {"cmd": cmd, "tx": tx, "at": sandbox_identity_token}
		voucher_created = self.check_voucher_created(tx)
		print("Voucher Created?", voucher_created)
		print("Current Transaction ID", tx)

		# post transaction ID to paypal url to get transaction details
		paypal_response = requests.post(sandbox_url, body)
		#check the Content-Type header in the response
		#urllib.parse could be the right place to start

		#split response line by line

		fields = paypal_response.text.split('\n')

		print("paypal_response status code", paypal_response.status_code)
		transaction_status = fields[0]
		print("Get Transaction Status", transaction_status)

		if(transaction_status == 'SUCCESS'):
			#convert response string to dict to extract fields
			transaction_fields = dict()
			for field in fields[1:(len(fields)-1)]:
				details = field.split('=')
				print("details", details)
				transaction_fields[details[0]] = details[1]
			print("transaction_fields", transaction_fields)

			#extract transaction fields
			amt = float(transaction_fields['mc_gross'])
			if (amt == 79.99 or amt == 59.99):
				print("amt == 79.99 or 59.99", amt, type(amt))
				membership = 'lifetime_membership'
			elif (amt == 23.99):
				print("amt == 23.99", amt, amt == 23.99, type(amt))
				membership = 'one_year_credit'
			else:
				print("amt ! 23.99 nor 79.99", amt, type(amt))
				membership = transaction_fields['option_selection1'] #only works with buy now button, not with shopping cart
			last_name = transaction_fields['last_name'].encode('utf-8')
			unquoted  = urllib.unquote(last_name)
			first_name = urllib.unquote(transaction_fields['first_name'].encode('utf-8'))
			last_name = urllib.unquote(transaction_fields['last_name'].encode('utf-8'))
			name = (first_name + ' ' + last_name).replace('+', ' ')
			customer_email = transaction_fields['payer_email'].replace('%40', '@')
			customer_country = transaction_fields['residence_country']
			if(customer_country == 'VN'):
				page_template = 'pages/paypal-vn.html'
			elif(customer_country == 'JP'):
				page_template = 'pages/paypal-jp.html'
			else:
				page_template = 'pages/paypal.html'
			print("country code / page template used: ", customer_country, page_template)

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
				self.post_to_gsheet(tx, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))
				self.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))
				self.send_email(name, customer_email, voucher_list, discount_code, customer_country)
				return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
			else:
				voucher_list = self.get_voucher_list(tx)
				return render(request, page_template, {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name, 'discount_code': discount_code})
		else:
			return render(request, page_template, {"error_message": "Your payment did not go through. Please try again"})

class Dashboard(View):
	def get(self, request):
		return render(request, 'pages/user-dash.html', {'GOOGLE_RECAPTCHA_SECRET_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

	def post(self, request):
		# Form Params
		email = request.POST.get('email')
		password = request.POST.get('password')
		request_type = request.POST.get('type')
		facebook_token = request.POST.get('facebook_token')
		server = request.POST.get('server')
		print("server:", server)
		# get google captcha
		CAPTCHA_URL = settings.CAPTCHA_URL
		values = {
			'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
			'response': request.POST.get(u'g-recaptcha-response', None),
			'remoteip': request.META.get("REMOTE_ADDR", None),
		}
		captcha_response = requests.post(CAPTCHA_URL, params=values)
		result = json.loads(captcha_response.text)['success']

		# change urls and tokens if there's a server params in url
		if server == 'staging':
			LOGIN_URL = settings.STAGING_LOGIN_URL
			DOWNLOAD_DATA_URL = settings.STAGING_DOWNLOAD_DATA_URL
			TOKEN = settings.DEVELOPMENT_TOKEN
		else:
			LOGIN_URL = settings.LOGIN_URL
			DOWNLOAD_DATA_URL = settings.DOWNLOAD_DATA_URL
			TOKEN = settings.PRODUCTION_TOKEN

		headers = {"x-access-token": TOKEN}
		# Check if it is a fb login
		if request_type == 'fb_login':
			body = {"facebook_token": facebook_token}
			response = requests.post(LOGIN_URL, headers=headers, json=body)
			print("response", response)
			print("headers", headers)
			print("LOGIN_URL", LOGIN_URL)
			if response.status_code == 200:
				session_token = json.loads(response.text)['session']
				return render(request, 'pages/dashboard.html', {"session_token": session_token, "email": 'facebook', "facebook_token": facebook_token, "server": server})
			else:
				error = 'Invalid email/password'
				return render(request, 'pages/user-dash.html', {'error': error})

		# handle download data request
		elif request_type == 'downloadData':
			session_token = request.POST.get('session-token')
			download_data_headers = {"x-access-token": TOKEN,  "x-session-token": session_token}
			response = requests.get(DOWNLOAD_DATA_URL + email, headers=download_data_headers)
			print("response", response)
			print("headers", headers)
			print("DOWNLOAD_DATA_URL", DOWNLOAD_DATA_URL)


			if response.status_code == 202:
				return render(request, 'pages/dashboard.html', {"success_msg": "A link to download your data has been sent to your email.", "display": "none"})
			else:
				return render(request, 'pages/user-dash.html', {"error": "An error has occured. Please log in and try again."})

		#handle delete request form. This elif allows using post as a faux delete request
		elif request_type == 'delete':
			session_token = request.POST.get('session-token')
			facebook_token = request.POST.get('facebook_token')
			# password = request.POST.get('password')
			# email = request.POST.get('email')
			# print ('delete email', email)
			delete_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
			if(email=='facebook'):
				body = {"type": "facebook", "facebook_token": facebook_token}
				print("facebook body: ", body)
			else:
				body = {"password": password}
			print("Delete Body: ", body)
			response = requests.delete(settings.DELETE_URL, headers=delete_headers, json=body)
			print("Response from delete: ", response.text)
			success_msg = "Your account was successfully deleted. If you changed your mind, please sign up again."
			if(response.status_code == 200):
				return render(request, 'pages/login.html', {"error": success_msg})
			else:
				return render(request, 'pages/user-dash.html', {"error": "Your account was not deleted. Please try again."})

		#regular email and password flow
		else:
			# Make call to user server
			body = {"email": email, "password": password}
			response = requests.post(LOGIN_URL, headers=headers, json=body)
			if response.status_code == 200:
				session_token = json.loads(response.text)['session']
				#check if captcha is valid
				if result:
					return render(request, 'pages/dashboard.html', {"session_token": session_token, "email": email, "password": password, "server": server})
				else:
					return render(request, 'pages/user-dash.html', {"error": "Only humans allowed!", "server": server})
			else:
				return render(request, 'pages/user-dash.html', {"error": "Invalid email/password.", "server": server})

class LoginView(View):

	def get(self, request):
		return render(request, 'pages/login.html', {'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

	def post(self, request):
		# Form Params
		email = request.POST.get('email')
		password = request.POST.get('password')
		voucher = request.POST.get('voucher')
		request_type = request.POST.get('type')
		server = request.POST.get('server')
		facebook_token = request.POST.get('facebook_token')
		# test the google recaptcha
		CAPTCHA_URL = settings.CAPTCHA_URL
		values = {
			'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
			'response': request.POST.get(u'g-recaptcha-response', None),
			'remoteip': request.META.get("REMOTE_ADDR", None),
		}
		captcha_response = requests.post(CAPTCHA_URL, params=values)
		result = json.loads(captcha_response.text)['success']

		# change urls and tokens there's a server params in url
		if server == 'staging':
			LOGIN_URL = settings.STAGING_LOGIN_URL
			BASE_VOUCHER_URL = settings.STAGING_VOUCHER_URL
			TOKEN = settings.DEVELOPMENT_TOKEN
		else:
			LOGIN_URL = settings.LOGIN_URL
			BASE_VOUCHER_URL = settings.VOUCHER_URL
			TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN}
		#debug
		print(LOGIN_URL, TOKEN)

		# Check if it is a fb login
		if request_type == 'fb_login':
			body = {"facebook_token": facebook_token}
			response = requests.post(LOGIN_URL, headers=headers, json=body)
			if response.status_code == 200:
				session_token = json.loads(response.text)['session']
				# check if voucher exists in hidden field
				if voucher != "":
					print("voucher is not null", voucher)
					voucher_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
					VOUCHER_URL = BASE_VOUCHER_URL + voucher
					# activate voucher with voucher in url
					response = requests.post(VOUCHER_URL, headers=voucher_headers)
					return render(request, 'pages/results.html')
				# render redeem form after login
				return render(request, 'pages/redeem.html', {"session_token": session_token, "server": server})
			else:
				error = 'Invalid email/password'
				return render(request, 'pages/login.html', {'error': error})

		else:
			body = {"email": email, "password": password}
			response = requests.post(LOGIN_URL, headers=headers, json=body)
			# Make call to user server
			if response.status_code == 200:
				session_token = json.loads(response.text)['session']
				if result:
					# check if voucher exists in hidden field
					if voucher != "":
						print("voucher is not null", voucher)
						voucher_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
						VOUCHER_URL = BASE_VOUCHER_URL + voucher
						# activate voucher with voucher in url
						response = requests.post(VOUCHER_URL, headers=voucher_headers)
						return render(request, 'pages/results.html')
					# render redeem form after login
					return render(request, 'pages/redeem.html', {"session_token": session_token, "server": server})
				else:
					return render(request, 'pages/login.html', {"error": "Only humans allowed!"})
			else:
				print("error", response.status_code, response.text, body)
				error = 'Invalid email/password'
				return render(request, 'pages/login.html', {'error': error})

class RedeemVoucherView(View):

	def get(self, request):
		return render(request, 'pages/login.html')

	def post(self, request):

		print("Form params: %s", request.body)
		# Params to post to user server
		session_token = request.POST.get('session_token')
		server = request.POST.get('server')
		voucher = request.POST.get('voucher')

		# Change token and url if server is staging
		if server == 'staging':
			TOKEN = settings.DEVELOPMENT_TOKEN
			VOUCHER_BASE_URL = settings.STAGING_VOUCHER_URL
		else:
			TOKEN = settings.PRODUCTION_TOKEN
			VOUCHER_BASE_URL = settings.VOUCHER_URL
		headers = {"x-access-token": TOKEN, "x-session-token": session_token}
		VOUCHER_URL = VOUCHER_BASE_URL + voucher
		# print("***********", headers)
		# Make call to user server
		response = requests.post(VOUCHER_URL, headers=headers)
		print(response.status_code, response.text)
		if response.status_code == 202:
			return render(request, 'pages/results.html')
		#check if user already adds voucher to account
		elif response.status_code == 400:
			error = json.loads(response.text)['message']
			#customize message
			if 'depleted' in error:
				error = "Voucher " + voucher + " has been redeemed and cannot be used again"
			elif 'already' in error:
				error = "You have already redeemed this type of voucher and cannot redeem another voucher. If you think this is a mistake, please contact support@elsanow.io"
			return render(request, 'pages/redeem.html', {'error': error, 'session_token': session_token})

		else:
			return render(request, 'pages/redeem.html', {'error': "Invalid Code", 'session_token': session_token})

class SignUp(View):

	def post(self, request):
		# form params
		username = request.POST.get('username')
		email = request.POST.get('email')
		password = request.POST.get('password')
		finish_onboard = request.POST.get('finish_onboard').lower() == 'true'
		facebook_token = request.POST.get('facebook_token')
		request_type = request.POST.get('type')
		server = request.POST.get('server')
		# change urls and tokens there's a server params in url
		if server == 'staging':
			SIGNUP_URL = settings.STAGING_SIGNUP_URL
			TOKEN = settings.DEVELOPMENT_TOKEN
		else:
			SIGNUP_URL = settings.SIGNUP_URL
			TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN}
		# check if it is a fb signup
		if request_type == "fb_signup":
			body = {"facebook_token": facebook_token, "finish_onboard": finish_onboard}
		else:
			body = {"email": email, "password": password, "finish_onboard": finish_onboard, "username": username}
		# make call to user server
		response = requests.post(SIGNUP_URL, headers=headers, json=body)
		print("sign_up resquests: ", response.text, response.status_code)

		if response.status_code == 201:
			#sign users in after they have successfully signed up
			login_response = requests.post(settings.LOGIN_URL, headers=headers, json=body)
			print("login requests: ", login_response.text, login_response.status_code)
			#get session token to pass to voucher
			session_token = json.loads(login_response.text)['session']
			return render(request, 'pages/redeem.html', {"welcome_message": "Welcome to Elsa!", "server": server, "session_token": session_token})
		elif response.status_code == 409:
			return render(request, 'pages/login.html', {"error": "Email already exists. Please sign in."})

		else:
			return render(request, 'pages/login.html', {"error": "Email already exists. Please sign in."})

def resetPassword(request):
	if request.method == 'POST':
		email = request.POST.get('email')
		server = request.POST.get('pw-server')
		if server == "staging":
			PASSWORD_RESET_URL = settings.STAGING_PASSWORD_RESET_URL + email
			TOKEN = settings.DEVELOPMENT_TOKEN
		else:
			PASSWORD_RESET_URL = settings.PASSWORD_RESET_URL + email
			TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN}
		response = requests.get(PASSWORD_RESET_URL, headers=headers)
		print(response.status_code, response.text)
		# message = json.loads(response.text)['message'] + ""
		message = "A link was sent to " + email + " to change your password. Please check your email and the Spam folder."
		if response.status_code == 200:
			return render(request, 'pages/login.html', {"error": message})
		else:
			return render(request, 'pages/login.html', {"error": "Invalid Email Address"})

def test(request):
	if request.method == 'GET':
		# xmlData = "<Leads><row no='1'><FL val='Last Name'>Smith</FL><FL val='Phone'>1234567890</FL><FL val='Email'>testing@testing.com</FL><FL val='Street'>Day St.</FL><FL val='Description'>testing</FL><FL val='Lead Source'>Referal</FL></row></Leads>"
		# url = "https://crm.zoho.com/crm/private/xml/Leads/insertRecords?newFormat=1&authtoken=152338430974694789f3495a36d9cded&scope=crmapi&xmlData" + xmlData
		# response = requests.post(url)
		# print("test response: ", response.text)
		sandbox_url = "https://www.sandbox.paypal.com/cgi-bin/webscr"
		tx = "2K725668P7366720S"
		sandbox_identity_token = "4VqUtHzj2Y4EsXXnfy1y2QNfq0zmIjgEU8_kSzHAL24y94CJruPYKSiwJ8q"
		cmd = "_notify-synch"
		body = {"cmd": cmd, "tx": tx, "at": sandbox_identity_token}
		paypal_response = requests.post(sandbox_url, body)

		# paypal_response.encoding = 'latin1'
		# print("encoding:", paypal_response.encoding)
		# print("unquote", urllib.unquote(paypal_response.text).decode('cp1252'))
		fields = paypal_response.text.split('\n')
		transaction_fields = dict()
		for field in fields[1:(len(fields)-1)]:
			details = field.split('=')
			transaction_fields[details[0]] = details[1]
		# print("transaction_fields", transaction_fields)
		last_name = transaction_fields['last_name'].encode('utf-8')
		unquoted  = urllib.unquote(last_name)
		print("unquoted", unquoted)
		return render(request, 'pages/test.html', {
		# 'paypal_code': 'FGT9QKYDQ3EV6'
		# "paypal_code": "V976EFZPBVD7N"
		# "paypal_code": "FGT9QKYDQ3EV6"
		"response": unquoted,
		# 'paypal_code': "FGT9QKYDQ3EV6", #sandbox
		'facebook_ids': _facebookIds()
		})


def sitemap(request):
	if request.method == 'GET':
		return render(request, 'pages/sitemap.xml')


def unsubscribe(request):
	if request.method == 'GET':
		return render(request, 'pages/unsubscribe.html')

def markdown_template(name):
	path = os.path.join(os.path.abspath(os.path.dirname(__file__)), "../templates/%s" % name)
	logging.info("Markdown template at %s", path)
	with open(path) as f:
		return mistune.markdown(f.read())

class MarkdownView(TemplateView):
	template_name = "markdown.html"
	markdown = None

	def get_context_data(self, **kwargs):
		context = super(MarkdownView, self).get_context_data(**kwargs)
		context["markdown"] = self.markdown
		return context

class PrivacyView(MarkdownView):
	markdown = markdown_template("privacy.md")

class TermsView(MarkdownView):
	markdown = markdown_template("terms.md")
