from django.http import HttpResponse
from django.shortcuts import render
from django.conf import settings
from django.views import View
from api.models import CodID
from api.config import voucher_json, prices, discount
import hashlib
import json
import logging
import requests

class Vouchers(View):
	def create_voucher(self, session_token, voucher_json):
		VOUCHER_URL = settings.VOUCHER_CREATION_URL
		TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN, "x-session-token": session_token}
		body = voucher_json
		print(body)
		try:
			response = requests.post(VOUCHER_URL, headers=headers, json=body, verify=False)
			print("response", response.text)
			obj = json.loads(response.text)

			return obj["vouchers"]
		except Exception as e:
			logging.exception(e)

	def get_session_token(self):
		LOGIN_URL = settings.VOUCHER_LOGIN_URL
		TOKEN = settings.PRODUCTION_TOKEN
		headers = {"x-access-token": TOKEN}
		body = {"email":"voucher@elsanow.io","password":"vienvien2elsa"}
		try:
			response = requests.post(LOGIN_URL, headers=headers, json=body, verify=False)
			session_token = json.loads(response.text)['session']
			return session_token
		except Exception as e:
			logging.exception(e)


# Create your views here.
class FPTGetCode(View):
	get_session_token = Vouchers.get_session_token
	create_voucher = Vouchers.create_voucher

	def check_hash(self, hash_param, membership_param, phone_param, content_sms):
		m = hashlib.sha256()
		m.update(bytes(phone_param, 'utf-8'))
		m.update(bytes(content_sms, 'utf-8'))
		m.update(bytes(membership_param, 'utf-8'))
		m.update(bytes("elsafpt", 'utf-8'))
		print(m.hexdigest())
		if hash_param == m.hexdigest():
			return True
		return False

	def check_membership(self, membership_param):
		memberships = prices.keys()
		if membership_param in memberships:
			return True
		return False

	def check_phone(self, phone_param):
		if len(phone_param) == 10:
			return True
		return False

	def check_content_sms(self, content_sms):
		return CodID.objects.filter(id=content_sms).exists()

	def updateDatabase(self, codID, voucher):
		c = CodID(id=codID)
		c.voucher_code = voucher
		c.save()

	def post(self, request):
		data = json.loads(request.body)
		print(data)
		content_sms = data["content_sms"]
		hash_param = data["hash"]
		phone_param = data["phone"]
		membership_param = data["membership"]

		if(not self.check_hash(hash_param, membership_param, phone_param, content_sms)):
			return HttpResponse(json.dumps({"msg" : "invalid hash"}), content_type='application/json', status = 403)

		if(not self.check_membership(membership_param)):
			return HttpResponse(json.dumps({"msg" : "invalid membership"}), content_type='application/json', status = 400)

		if (not self.check_phone(phone_param)):
			return HttpResponse(json.dumps({"msg" : "phone must be 10 digits"}), content_type='application/json', status = 400)

		if (not self.check_content_sms(content_sms)):
			return HttpResponse(json.dumps({"msg" : "invalid content_sms"}), content_type='application/json', status = 404)

		# voucher_json["value"] = membership_param
		# voucher_json["amount"] = prices[membership_param]
		# voucher_json["discount"] = discount[membership_param]
		# session_token = self.get_session_token()
		# voucher = self.create_voucher(session_token, voucher_json)


		return HttpResponse(json.dumps({'voucher' : "TESTFPTVOUCHERCODE"}), content_type='application/json', status=200)
