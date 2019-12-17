import os
import json
import requests
import logging
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from zohoelsa.models import Token, Leads

reader = GeoIP2(settings.GEOIP_PATH)
logger = logging.getLogger('logdna')


__all__ = ['get_token', 'refresh_token', 'get_lead_by_lead_id', 'get_deal_from_deal_zoho', 'get_info_from_contact_zoho',
           'get_client_info']


def get_client_info(record_id):
    token = get_token()
    client_info = {}
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
        json_response = json.loads(response.text)['data'][0]
        client_info["membership"] = json_response['Package_sold']
        client_info["pick_address"] = json_response["Pick_up_address_N_i_l_y_h_ng"]
        client_info["client_name"] = json_response['Contact_Name']['name']
        client_info["client_city"] = json_response['City_Th_nh_Ph']
        client_info["client_district"] = json_response['District_Qu_n_Huya_n']
        client_info["client_ward"] = json_response['Ward_Ph_ng_X1']
        client_info["tel"] = json_response["Phone_number"]
        client_info["amount"] = json_response["Amount"]
        client_info["address"] = json_response["Address"]
        client_info["pick_name"] = json_response["Pick_Name"]
        client_info["pick_tel"] = json_response["Pick_Tel"]
    except Exception as e:
        logger.exception(f"get_client_info(): getting record ID {record_id} from zoho failed: ")
    return client_info


def get_lead_by_lead_id(lead_id, token):
    url = "https://www.zohoapis.com/crm/v2/Leads/" + lead_id
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    response = requests.get(url, headers=headers)
    return response.text


def get_deal_from_deal_zoho(record_id):
    token = get_token()
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
        deal_info = json.loads(response.text)['data'][0]
    except Exception as e:
        logger.exception(f'get_deal_from_deal_zoho({record_id})')
        deal_info = False
    return deal_info


def get_info_from_contact_zoho(contact_id):
    token = get_token()
    url = "https://www.zohoapis.com/crm/v2/Contacts/" + contact_id + "?fields=Email,Phone,Full_Name"
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
        info = json.loads(response.text)['data'][0]
    except Exception as e:
        logger.exception(f'get_info_from_contact_zoho({contact_id})')
        info = False
    return info


def refresh_token():
    CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
    CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
    REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
    URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
          "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
    response = requests.post(URL)
    logger.info('Hit refresh token: %s' % response.text)
    try:
        ACCESS_TOKEN = json.loads(response.text)["access_token"]
    except Exception as e:
        logger.exception('refresh_token')
        ACCESS_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"

    return ACCESS_TOKEN


def get_token():
    try:
        t = Token.objects.last()
        if t.is_expired():
            t.access_token = refresh_token()
            t.save()
    except:
        try:
            t = Token(access_token=refresh_token())
            t.save()
            return t.access_token
        except:
            return refresh_token()


def update_shipment_status(crm_id, delivery_status, reason='', zoho_access_token=None):
    if delivery_status:
        if not zoho_access_token:
            zoho_access_token = get_token()
        url = "https://www.zohoapis.com/crm/v2/Deals/" + crm_id
        data = {
            "data": [
                {
                    "Delivery_Status": delivery_status,
                    "Reason_1": reason,
                }
            ],
            "wf_trigger": "true"
        }
        headers = {"Authorization": "Zoho-oauthtoken " + zoho_access_token}
        try:
            response = requests.put(url, json=data, headers=headers)
            return response.text
        except:
            return None


# def updateTempLeadId(record_id, headers, date):
#     try:
#         t = Token.objects.last()
#         if t.is_expired():
#             t.access_token = refresh_token()
#             t.save()
#         logger.info("Zoho Access Token: %s" % t)
#     except Exception as e:
#         t = Token(access_token=refresh_token())
#         t.save()
#         logger.error("Error getting token from db: %s. New token: %s" % (e, t))
#
#     return t.access_token
