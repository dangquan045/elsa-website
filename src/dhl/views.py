from dhl import settings
from django.shortcuts import render
from django.views import View
import datetime
import logging
import json
import requests
import time
dhl_request = {
	"labelRequest": {
		"hdr": {
			"messageType": "LABEL",
			"accessToken": None,
			"messageDateTime": None,
			"messageVersion": "1.4",
			"messageLanguage": "en"
		},
		"bd": {
			"inlineLabelReturn": "U",
			"customerAccountId": None,
			"pickupAccountId": "5351119",
			"soldToAccountId": "5000000003",
			"handoverMethod": None,
			"shipmentItems": [
				{
					"consigneeAddress": {
					},
					"shipmentID": None,#"2TH15107346524631", #crm_id
					"deliveryConfirmationNo": None,#"238643",
					"packageDesc": None,#"PKG_desc",
					"totalWeight": 1,
					"totalWeightUOM": "G",
					"dimensionUOM": "cm",
					"height": 120.0,
					"length": 5.0,
					"width": 0.0,
					"customerReference1": None,
					"customerReference2": None,
					"productCode": "PDO",
					"incoterm": None,
					"contentIndicator": None,
					"codValue": None, #client_info['amount']
					"insuranceValue": None,
					"freightCharge": None,
					"totalValue": None,
					"currency": "VND",
					"remarks": "remarks to test",
					"valueAddedServices": {
						"valueAddedService": [
							{
								"vasCode": "PPOD"
							}
						]
					},
					"isMult": "false",
					"deliveryOption": "C",
				}
			],
			"label": {
				"pageSize": "400x600",
				"format": "PNG",
				"layout": "1x1"
			}
		}
	}
}
# get access token via a get request
def get_access_token():
	PARAMS = {
		"clientId": settings.DHL_TEST_CLIENT_ID,
		"password": settings.DHL_TEST_API_PW,
		"returnFormat": "JSON"
	}
	response = requests.get(settings.DHL_URL + settings.AUTHENTICATION_ENDPOINT, params = PARAMS)
	return json.loads(response.text)["accessTokenResponse"]["token"]

def fill_dhl_request(dhl_fields, client_info, crm_id):
	try:
		ts = time.time()
		date_time_string = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%dT%H:%M:%S')
		dhl_fields["labelRequest"]["hdr"]["accessToken"] = get_access_token()
		dhl_fields["labelRequest"]["hdr"]["messageDateTime"] = date_time_string
		dhl_fields["labelRequest"]["bd"]["shipmentItems"][0]["shipmentID"] = "VNBWA" + crm_id
		dhl_fields["labelRequest"]["bd"]["shipmentItems"][0]["codValue"] = client_info["amount"]
		dhl_fields["labelRequest"]["bd"]["shipmentItems"][0]["consigneeAddress"] = {
			"name": client_info["client_name"],
			"address1": client_info["address"],
			"address2": client_info["client_ward"],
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
	print(response.text)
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
		dhl_fields = fill_dhl_request(dhl_request, self.client_info, "1234123112")
		print(dhl_fields)
		post_to_dhl(dhl_fields)
		return render(request, 'pages/about.html')
