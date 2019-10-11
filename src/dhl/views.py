from dhl import settings
from dhl.models import Token, Shipment
from dhl.config import dhl_request, tracking_request, delivery_status
from django.http import HttpResponse
from django.shortcuts import render
from django.views import View
from elsawebsite import utilities_views as utilities
import datetime
import logging
import json
import requests
import time


# get access token via a get request
def refresh_token():
    PARAMS = {
        "clientId": settings.DHL_CLIENT_ID,
        "password": settings.DHL_API_PW,
        "returnFormat": "JSON"
    }
    try:
        response = requests.get(settings.DHL_URL + settings.AUTHENTICATION_ENDPOINT, params=PARAMS)
    except Exception as e:
        logging.exception(e)
    return json.loads(response.text)["accessTokenResponse"]["token"]


def get_token():
    try:
        t = Token.objects.last()
        if t.is_expired():
            t.access_token = refresh_token()
            t.save()
    except:
        t = Token(access_token=refresh_token())
        t.save()
        logging.exception(e)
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
            "state": client_info["client_city"],  # "PICKUPstate",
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
    response = requests.post(settings.DHL_URL + settings.LABEL_ENDPOINT,
                             headers=headers, json=dhl_fields)
    print("==== response: %s" % response.text)
    return response


def dhl_driver(client_info, crm_id):
    dhl_fields = fill_dhl_request(dhl_request, client_info, crm_id)
    new_shipment = Shipment(dhl_id="VNBWA" + crm_id, delivery_status="71005")
    new_shipment.save()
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
    def get_tracking_status_helper(self, res):
        shipment_status = {}
        try:
            shipment_items = json.loads(res)["trackItemResponse"]["bd"]["shipmentItems"]
        except Exception as e:
            logging.warning(e)
        for item in shipment_items:
            id = item["shipmentID"]
            status = item["events"][0]["status"]
            shipment_status[id] = status
        return shipment_status

    def update_zoho(self, shipment_status):
        data = {}
        zoho_access_token = utilities.get_token()
        for id in shipment_status:
            url = "https://www.zohoapis.com/crm/v2/Deals/" + id.replace("VNBWA", "")
            try:
                if delivery_status[shipment_status[id]]:
                    data = {
                        "data": [
                            {
                                "Delivery_Status": delivery_status[shipment_status[id]],
                            }
                        ],
                        "wf_trigger": "true"
                    }
                    headers = {"Authorization": "Zoho-oauthtoken " + zoho_access_token}
                    response = requests.put(url, json=data, headers=headers)
                    logging.debug("update zoho response: %s" % response.text)
                    if shipment_status[id] == '77222':
                        t = Shipment.objects.get(dhl_id=id)
                        t.remitted = True
                        t.save()
            except Exception as e:
                logging.exception(e)

    def get_tracking_status(self, shipment_ids):
        ts = time.time()
        date_time_string = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%dT%H:%M:%S')
        tracking_request["trackItemRequest"]["hdr"]["accessToken"] = get_token()
        tracking_request["trackItemRequest"]["hdr"]["messageDateTime"] = date_time_string
        tracking_request["trackItemRequest"]["bd"]["trackingReferenceNumber"] = shipment_ids
        headers = {"Content-Type": "application/json"}
        try:
            response = requests.post(settings.DHL_URL + settings.TRACKING_ENDPOINT,
                                    headers=headers,
                                    json=tracking_request
                                    )
        except Exception as e:                            
            logging.exception(e)
        return self.get_tracking_status_helper(response.text)

    def get(self, request):
        # self.update_zoho()
        shipment_ids = []
        queryset = Shipment.objects.filter(
            remitted=False).values_list('dhl_id', flat=True)

        for query in queryset:
            shipment_ids.append(query)

        chunks = [shipment_ids[x:x+100] for x in range(0, len(shipment_ids), 99)]

        for chunk in chunks:
            shipment_status = self.get_tracking_status(chunk)
            self.update_zoho(shipment_status)

        return HttpResponse(json.dumps({'status': 200}),
                            content_type='application/json',
                            status=200
                            )
