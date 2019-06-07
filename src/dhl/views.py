from dhl import settings
from dhl.models import Token
from dhl.config import dhl_request, tracking_request, delivery_status
from django.http import HttpResponse
from django.shortcuts import render
from django.views import View
import datetime
import logging
import json
import requests
import time

# get access token via a get request
def refresh_token():
	PARAMS = {
		"clientId": settings.DHL_TEST_CLIENT_ID,
		"password": settings.DHL_TEST_API_PW,
		"returnFormat": "JSON"
	}
	response = requests.get(settings.DHL_URL + settings.AUTHENTICATION_ENDPOINT, params = PARAMS)
	return json.loads(response.text)["accessTokenResponse"]["token"]

def get_token():
	try:
		t = Token.objects.last()
		if t.is_expired():
			t.access_token = refresh_token()
			t.save()
	except Exception as e:
		t = Token(access_token=refresh_token())
		t.save()
	return t.access_token

def fill_dhl_request(dhl_fields, client_info, crm_id):
	try:
		ts = time.time()
		date_time_string = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%dT%H:%M:%S')
		dhl_fields["labelRequest"]["hdr"]["accessToken"] = get_token()
		dhl_fields["labelRequest"]["hdr"]["messageDateTime"] = date_time_string
		dhl_fields["labelRequest"]["bd"]["shipmentItems"][0]["shipmentID"] = "VNBWA" + crm_id
		dhl_fields["labelRequest"]["bd"]["shipmentItems"][0]["codValue"] = client_info["amount"]
		dhl_fields["labelRequest"]["bd"]["shipmentItems"][0]["consigneeAddress"] = {
			"name": client_info["client_name"],
			"address1": client_info["address"],
			"address2": client_info["client_ward"],
			"address3": client_info["membership"],
			"city": client_info["client_district"],
			"state": client_info["client_city"],#"PICKUPstate",
			# "district": client_info["client_district"],
			"country": "VN",
			"phone": client_info["tel"]
		}
		dhl_fields["labelRequest"]["bd"]["shipmentItems"][0]["packageDesc"] = client_info["membership"]
		return dhl_fields
	except Exception as e:
		logging.exception(e)

def post_to_dhl(dhl_fields):
	headers = {"Content-Type": "application/json"}
	response = requests.post(settings.DHL_URL + settings.LABEL_ENDPOINT, headers=headers, json=dhl_fields)
	return response

def dhl_driver(client_info, crm_id):
	dhl_fields = fill_dhl_request(dhl_request, client_info, crm_id)
	return post_to_dhl(dhl_fields)


# Create your views here.
class TestDHL(View):
	client_info = {}
	client_info["membership"] = "lifetime_membership"
	client_info["client_name"] = "Vien Van"
	client_info["client_city"] = "Hồ Chí Minh"
	client_info["client_district"] = "Quận Bình Thạnh"
	client_info["client_ward"] = "Phuong 2"
	client_info["tel"] = "1231231231"
	client_info["amount"] = 10000.00
	client_info["address"] = "92 Nguyễn Hữu Cảnh"

	def get(self, request):
		print(get_token())
		dhl_fields = fill_dhl_request(dhl_request, self.client_info, "12345678")
		print(dhl_fields)
		post_to_dhl(dhl_fields)
		return render(request, 'pages/about.html')

class Tracking(View):
	def get_tracking_status(self, shipment_ids):
		ts = time.time()
		date_time_string = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%dT%H:%M:%S')
		tracking_request["trackItemRequest"]["hdr"]["accessToken"] = get_token()
		tracking_request["trackItemRequest"]["hdr"]["messageDateTime"] = date_time_string
		tracking_request["trackItemRequest"]["bd"]["trackingReferenceNumber"] = shipment_ids
		headers = {"Content-Type": "application/json"}
		print(tracking_request)
		response = requests.post(settings.DHL_URL + settings.TRACKING_ENDPOINT, headers=headers, json=tracking_request)
		print(response.text)

	def get(self, request):
		shipment_ids = ["VNBWA3360854000017880570", "VNBWA3360854000017877115", "VNBWA3360854000017875827"]
		self.get_tracking_status(shipment_ids)
		return HttpResponse(json.dumps({'status' : 200}), content_type='application/json', status=200)
