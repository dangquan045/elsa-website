from dhl import settings
from dhl.models import Token
from dhl.config import dhl_request, tracking_request, delivery_status
import datetime
import logging
import json
import requests
import time
from elsawebsite.utils.cod import create_new_shipment

__all__ = [
    'get_tracking_status', 'get_token', 'fill_dhl_request', 'post_to_dhl', 'dhl_driver',
    'get_tracking_status_helper'
]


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
        logging.exception('get token')
        t = Token(access_token=refresh_token())
        t.save()

    return t.access_token


def get_tracking_status_helper(res):
    shipment_status = {}
    try:
        shipment_items = json.loads(res)["trackItemResponse"]["bd"]["shipmentItems"]
        for item in shipment_items:
            _id = item["shipmentID"]
            status = item["events"][0]["status"]
            shipment_status[_id] = status
    except KeyError as ee:
        logging.warning(f'get_tracking_status from dhl {ee}')
    except Exception as e:
        logging.exception('get_tracking_status from dhl')
    return shipment_status


def get_tracking_status(shipment_ids):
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
        return get_tracking_status_helper(response.text)
    except Exception as e:
        logging.exception('get_tracking_status from dhl')
        return {}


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
    shipment_status = json.loads(response.text)[
        'labelResponse']['bd']['responseStatus']['code'] == '200'
    label_content = json.loads(response.text)[
        'labelResponse']['bd']['labels'][0]['content']

    if not shipment_status:
        error = json.loads(response.text)[
            'labelResponse']['bd']['labels'][0]['responseStatus']['messageDetails']
        status = "Fail"
        return shipment_status, label_content, status, error
    return shipment_status, label_content, "Success", ""


def dhl_driver(client_info, crm_id):
    dhl_fields = fill_dhl_request(dhl_request, client_info, crm_id)
    shipment_status, label_content, status, error = post_to_dhl(dhl_fields)
    if shipment_status:
        # new_shipment = Shipment(dhl_id="VNBWA" + crm_id,
        #                         delivery_status="71005",
        #                         delivery_message=delivery_status.get("71005"))
        # new_shipment.save()
        create_new_shipment(crm_id,
                            delivery_status="71005",
                            delivery_message=delivery_status.get("71005"))
    return shipment_status, label_content, status, error
