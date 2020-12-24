import json
import logging
import random
import time
from functools import wraps
from typing import Tuple

import pendulum
import requests

from elsawebsite.elsa_dw.facebook.ads.ads_info import FacebookAdsInfo
from elsawebsite.elsa_dw.vilidate_email import remove_vietnamese_accent, validate_email
from elsawebsite.elsa_dw.zoho.auth.token_handler import TokenPersistenceHandler, TokenHandler
from elsawebsite.elsa_dw.zoho.crm.client import CRMClient
from helper import profile as pf
from . import zoho_fake, zoho_v1

logger = logging.getLogger(__name__)


def fake_zoho(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            crm_id = ''
            if args and len(args) > 0:
                crm_id = args[0]
            if crm_id and 'NONZOHO' in crm_id:
                try:
                    method_to_call = getattr(zoho_fake, str(func.__name__))
                    return method_to_call(*args, **kwargs)
                except:
                    logger.exception(f'FAKE ZOHO exception {func.__name__} {args} {kwargs}')
                    pass
            else:
                return func(*args, **kwargs)
        except Exception as e:
            logger.exception(f'ZOHO Tomia exception {str(e)} {args}')
            method_to_call = getattr(zoho_v1, str(func.__name__))
            return method_to_call(*args, **kwargs)
            pass

    return wrapper


def get_token_from_redis():
    crm_token = TokenHandler().token_controller()
    return crm_token


def create_lead_handler(crm_insert_data):
    if crm_insert_data.get("data")[0]["Lead_Source"] in ["LP18", "LP22"]:
        is_emailmkt_lp = True
    else:
        is_emailmkt_lp = False

    if is_emailmkt_lp:
        # Avoid LP22 spam refresh new access token get max attempt per hour then website refresh token will be revoked
        # Assume the tokens updating the latest
        token = get_token_from_redis()
    else:
        token = zoho_v1.get_zoho_token()

    url = "https://www.zohoapis.com/crm/v2/Leads"
    headers = {"Authorization": "Zoho-oauthtoken " + str(token)}
    response = requests.post(url=url, json=crm_insert_data, headers=headers)

    logger.info(json.loads(response.text))
    if response.status_code == 201:
        response_json = json.loads(response.text)

        crm_id = response_json["data"][0]["details"]["id"]
        logger.info("Sync lead to ZohoCRM. Data: {} crm_id: {}".format(
            crm_insert_data, crm_id))
        return crm_id

    elif json.loads(response.text)["code"] == "INVALID_TOKEN":
        logger.error(f"An error occurred while creating new Lead, trying new one")
        time.sleep(random.random())
        TokenHandler().refresh_access_token() if is_emailmkt_lp else zoho_v1.get_zoho_token(refresh=True)
        return None


@pf.logger_args
@fake_zoho
def create_lead_crm(name, phone, email, lead_source, membership,
                    facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='', gclid_field='',
                    city='', district='', ward='',
                    post_data={},
                    query_dict={},
                    order_info={},
                    **kwargs) -> str:
    UNDEFINED_VALUE = "Undefined"
    """
    Prefix
    c: common
    f: facebook ads
    g: google ads
    """

    # TODO: Load CRM_METADATA from dw_apis_core module later.
    # Normalize the utm_medium key
    # if facebook_adset:
    #     c_utm_medium = facebook_adset
    if "facebook_adset" in query_dict:
        c_utm_medium = query_dict.get("facebook_adset", UNDEFINED_VALUE)
    elif "utm_medium" in query_dict:
        c_utm_medium = query_dict.get("utm_medium", UNDEFINED_VALUE)
    else:
        c_utm_medium = UNDEFINED_VALUE

    # Normalize the common paramters
    c_lead_source = post_data.get("lead_source")
    c_utm_source = query_dict.get("utm_source")
    c_utm_campaign = query_dict.get("utm_campaign")
    c_utm_content = query_dict.get("utm_content")
    c_utm_term = query_dict.get("utm_term")
    c_assess_status = query_dict.get("status", "")

    c_gender = post_data.get("Gender", "")
    c_job_title = post_data.get("Job_Title", "")
    c_why_elsa = post_data.get("Why_ELSA", "")
    c_age = post_data.get("Age", "")
    c_need = post_data.get("Need", "")
    c_children_name = post_data.get("children_name", "")
    c_children_old = post_data.get("children_old", "")
    c_name_agents = post_data.get("name_agents", "")
    c_name_fanpage = post_data.get("name_fanpage", "")
    c_note = post_data.get("Note", "")
    c_lead_detail = post_data.get("lead_detail", "")

    # Normalize the ad id for facebook ads
    f_campaign_id = query_dict.get("campaign_id")
    f_adset_id = query_dict.get("adset_id")
    f_ads_id = query_dict.get("ads_id")
    f_fbclid = query_dict.get("fbclid")

    # Normalize the ad id for google ads
    g_campaign_id = query_dict.get("campaignid")
    g_adgroup_id = query_dict.get("adgroupid")
    g_ad_id = query_dict.get("adid")
    g_keyword = query_dict.get(r"keyword")
    g_matchtype = query_dict.get(r"matchtype")
    g_gclid = query_dict.get("gclid")

    crm_insert_data = {
        "data": [
            {
                **kwargs,
                "Last_Name": name,
                "Phone": phone,
                "Email": email,
                "Lead_Source": c_lead_source if c_lead_source else lead_source,
                "Package": membership,
                "UTM_Medium_1": c_utm_medium,
                "UTM_Source": c_utm_source if c_utm_source else utm_source,
                "UTM_Campaign": c_utm_campaign if c_utm_campaign else utm_campaign,
                "UTM_Content": c_utm_content if c_utm_content else utm_content,
                "UTM_Term": c_utm_term if c_utm_term else utm_term,
                "campaign_id": f_campaign_id or g_campaign_id or "",
                "adset_id": f_adset_id or g_adgroup_id or "",
                "ads_id": f_ads_id or g_ad_id or "",
                "G_Keyword": g_keyword,
                "G_Matchtype": g_matchtype,
                "GCLID_Field": g_gclid if g_gclid else gclid_field,
                "FBCLID_Field": f_fbclid,
                "assess_status": c_assess_status,
                "Age": c_age,
                "Need": c_need,
                "Job_Title": c_job_title,
                "Why_ELSA": c_why_elsa,
                "Gender": c_gender,
                "Children_Name": c_children_name,
                "Children_Old": c_children_old,
                "Agents": c_name_agents,
                "Fanpages": c_name_fanpage,
                "Note": c_note,
                "Lead_Detail": c_lead_detail,
                "City": city,
                "District": district,
                "Ward": ward,
            }
        ]
    }
    try:
        create_lead_attempts_retry = 2
        while create_lead_attempts_retry > 0:
            crm_id = create_lead_handler(crm_insert_data)
            if not crm_id:
                create_lead_attempts_retry += -1
            else:
                break

        if crm_id is None:
            raise ValueError("crm is None")

        return crm_id

    except Exception as e:
        logger.error(e)
        raise e


@pf.logger_args
def create_chatbot_lead(last_name: str, phone_number: str, email: str, amount: int,
                        package: str, ad_id: str, source: str,
                        level: str, promotion: str, plugin: str, messenger_user_id: str,
                        street='', ward='', district='', city='', note='',
                        ) -> str:
    if isinstance(last_name, str):
        last_name = last_name[0:80]
    else:
        raise ValueError("Last_name must be string")

    if email:
        email = remove_vietnamese_accent(email)
        # If email incorrect format, use noinfo@elsanow.io instead
        email = email if validate_email(email) else "noinfo@elsannow.io"

    # Mapping Facebook Ads
    """
    Split ad_id from ref. E.g: 'ad id: 23844365936110009'
    """
    if ad_id.__contains__('ad id'):
        ad_id = ad_id.replace('ad id: ', '')
        campaign_id, campaign_name, adset_id, adset_name, ads_id, ads_name = _get_ad_info(ad_id)
    else:
        campaign_id, campaign_name, adset_id, adset_name, ads_id, ads_name = ("",) * 6

    if package == "one_year_credit":
        package_name = "KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM"
    elif package == "two_years_credit":
        package_name = "KHÓA HỌC NÓI TIẾNG ANH ELSA 2 NĂM"
    else:
        package = "lifetime_membership"
        package_name = "KHÓA HỌC NÓI TIẾNG ANH ELSA KHÔNG GIỚI HẠN"

    if promotion in ['null', None]:
        if 'JSON Ad' in source and ad_id.isdigit():
            lead_source = "CB_MSG"
        else:
            lead_source = 'CB_Direct'
    else:
        if 'JSON Ad' in source and ad_id.isdigit():
            lead_source = "CB_MSG"
        else:
            lead_source = 'CB_RMK'

    crm_insert_data = {
        "data": [
            {
                "Last_Name": last_name,
                "Phone": phone_number,
                "Email": email,
                "Lead_Source": lead_source,
                "Package": package,
                "Package_Name": package_name,
                "Amount": amount,
                "Promotions": promotion,
                "UTM_Source": "Facebook_",
                "UTM_Medium_1": campaign_name,
                "UTM_Campaign": adset_name,
                "UTM_Content": ads_name,
                "UTM_Term": "Chatfuel",
                "campaign_id": campaign_id,
                "adset_id": adset_id,
                "ads_id": ads_id,
                "messenger_user_id": messenger_user_id,
                "Entity_Lead_Source": "FB_Chatbot",
                "plugin": plugin,
                "level": level,
                "Street": street,
                "Ward": ward,
                "Distric": district,
                "City_new": city,
                "Note": note,
            }
        ]

    }
    try:
        create_lead_attempts_retry = 2
        while create_lead_attempts_retry > 0:
            crm_id = create_lead_handler(crm_insert_data)
            if not crm_id:
                create_lead_attempts_retry += -1
            else:
                break

        if crm_id is None:
            raise ValueError("crm is None")

        return crm_id

    except Exception as e:
        logger.error(e)
        raise e


def _get_ad_info(ad_id) -> Tuple:
    ad_info: tuple = FacebookAdsInfo().get_ad_info_from_ad_id(ad_id)
    account_id = list(list(ad_info)[0].keys())[0]
    account_name = list(list(ad_info)[0].values())[0]
    campaign_id = list(list(ad_info)[1].keys())[0]
    campaign_name = list(list(ad_info)[1].values())[0]
    adset_id = list(list(ad_info)[2].keys())[0]
    adset_name = list(list(ad_info)[2].values())[0]
    ads_id = list(list(ad_info)[3].keys())[0]
    ads_name = list(list(ad_info)[3].values())[0]

    return campaign_id, campaign_name, adset_id, adset_name, ads_id, ads_name


@fake_zoho
def get_client_info(record_id):
    client_info = {}
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    headers = {"Authorization": "Zoho-oauthtoken " + zoho_v1.get_zoho_token()}
    try:
        # response = crm_client.deals.get_deal_by_deal_id(record_id=record_id)
        response = requests.get(url=url, headers=headers)
        logger.info(f"get_client_info(): getting record ID {record_id} - response {json.loads(response.text)}")
        json_response = json.loads(response.text)['data'][0]
        client_info["membership"] = json_response['Package_sold']
        client_info["package"] = package_sold_to_membership(json_response['Package_sold'])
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
        note = json_response.get("deal_notes") or "KHÓA HỌC NÓI TIẾNG ANH ELSA CHUẨN BẢN XỨ, CHO MỞ HÀNG"
        client_info["note"] = note[:120]

    except Exception as e:
        logger.exception(f"get_client_info(): getting record ID {record_id} from zoho failed: {str(e)}")
        return None
    return client_info


@fake_zoho
def get_lead_by_lead_id(lead_id):
    """
    Returns the informations for single deal by lead id.
    If the lead has been converted, will search in Converted Leads Module
    """
    token = zoho_v1.get_zoho_token()
    crm_client = CRMClient(crm_token=token)
    response = crm_client.leads.get_lead_by_lead_id(record_id=lead_id)
    try:
        if isinstance(response, requests.Response):
            if response.status_code == 200:
                return response.text

            elif response.status_code == 204:
                logger.warning(f"Record {lead_id} was converted/deleted, try to search on Converted Lead")
                try:
                    response = crm_client.leads.search_lead(converted='both', criteria=f'crm_lead_id:equals:{lead_id}')
                    return response.text

                except Exception as e:
                    raise e

    except Exception as ex:
        raise ex


@fake_zoho
def get_deal_from_deal_zoho(record_id):
    raise ValueError('Unimplemented')
    try:
        response = crm_client.deals.get_deal_by_deal_id(record_id=record_id)
        deal_info = json.loads(response.text)['data'][0]
    except Exception:
        deal_info = {}
    return deal_info


def get_lead_from_deal_zoho(record_id='', deal_info={}):
    if not deal_info:
        deal_info = get_deal_from_deal_zoho(record_id)
    return deal_info.get('crm_lead_id')


@fake_zoho
def get_info_from_contact_zoho(contact_id):
    token = zoho_v1.get_zoho_token()
    crm_client = CRMClient(crm_token=token)
    try:
        response = crm_client.contacts.get_contact_by_contact_id(contact_id)
        info = json.loads(response.text)['data'][0]
    except Exception as e:
        logger.exception(f'get_info_from_contact_zoho({contact_id})')
        info = False
    return info


def package_sold_to_membership(package_sold):
    membership = 'lifetime_membership'
    if package_sold.lower().endswith('1 năm') or package_sold.lower() == 'one_year_credit':
        membership = 'one_year_credit'

    elif package_sold.lower().endswith('6 tháng') or package_sold.lower() == 'six_months_credit':
        membership = 'six_months_credit'

    elif package_sold.lower().endswith('3 tháng') or package_sold.lower() == 'three_months_credit':
        membership = 'three_months_credit'

    elif package_sold.lower().endswith('1 tháng') or package_sold.lower() == 'one_month_credit':
        membership = 'one_month_credit'

    elif package_sold.lower().endswith('2 năm') or package_sold.lower() == 'two_years_credit':
        membership = 'two_years_credit'

    return membership


@fake_zoho
def get_data_from_deal_v0(crm_id):
    deal_info = get_deal_from_deal_zoho(crm_id)
    customer_info = get_info_from_contact_zoho(deal_info['Contact_Name']['id'])
    membership = package_sold_to_membership(deal_info['Package_sold'])
    email = customer_info.get('Email')
    name = customer_info['Full_Name']
    phone = customer_info['Phone']
    return name, email, phone, membership, crm_id, deal_info['Stage']


def extract_deal_info_for_sms(crm_id, deal_info):
    if deal_info:
        email = deal_info.get('Email')
        if not email:
            customer_info = get_info_from_contact_zoho(deal_info['Contact_Name']['id'])
            email = customer_info.get('Email')
        name = deal_info['Deal_Name']
        phone = deal_info['Phone_number']
        stage = deal_info['Stage']
        membership = package_sold_to_membership(deal_info['Package_sold'])
        return name, email, phone, membership, crm_id, stage
    return None


def extract_deal_info_for_tracking(deal_info):
    if deal_info:
        lead_source = deal_info['Lead_Source'] or ''
        amount = float(deal_info['Amount'])
        currency = deal_info.get('$currency_symbol', 'VND')
        voucher_list = [deal_info.get('Code', '')]
        lead_id = deal_info.get('crm_lead_id')
        return lead_source, amount, currency, voucher_list, lead_id
    return None


@fake_zoho
def get_data_from_deal(crm_id):
    deal_info = get_deal_from_deal_zoho(crm_id)
    return extract_deal_info_for_sms(crm_id, deal_info)


@fake_zoho
def get_amount_from_deal(crm_id):
    raise ValueError('Unimplemented')
    deal_info = get_deal_from_deal_zoho(crm_id)
    if deal_info:
        code = deal_info['Code']
        amount = deal_info['Amount']
        email = deal_info.get('Email')
        if not email:
            customer_info = get_info_from_contact_zoho(deal_info['Contact_Name']['id'])
            email = customer_info.get('Email')
        name = deal_info['Deal_Name']
        phone = deal_info['Phone_number']
        stage = deal_info['Stage']
        membership = package_sold_to_membership(deal_info['Package_sold'])
        return code, amount, name, email, phone, membership, crm_id, stage
    return None


@fake_zoho
def update_crm_field(record_id, field, value, _type="LEAD"):
    # if _type not in ["LEAD", "DEAL"]:
    #     raise ValueError("_type must be in LEAD, DEAL")
    # client = crm_client.leads if _type == "LEAD" else crm_client.deals
    if value:
        if _type == "LEAD":
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
        elif _type == "DEAL":
            url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
        else:
            raise ValueError('UNIMPLEMENTED')
        data = {"data": [{field: value}],
                "wf_trigger": "true"}
        headers = {"Authorization": "Zoho-oauthtoken " + zoho_v1.get_zoho_token()}
        try:
            # response = client.update_record(record_id=record_id, data=data)
            response = requests.put(url, json=data, headers=headers)
            logger.info(f'update_crm_field {_type} record_id {record_id}, {field} {value}: {response.text}')
            response = zoho_v1.retry_put_zoho_with_new_token(response, url, data)
        except Exception as e:
            logger.exception(f'update_crm_field {_type} record_id {record_id}, {field} {value} cause {e}')
            return None


@fake_zoho
def update_crm_fields(record_id, field_value, _type="LEAD"):
    # if _type not in ["LEAD", "DEAL"]:
    #     raise ValueError("_type must be in LEAD, DEAL")
    # client = crm_client.leads if _type == "LEAD" else crm_client.deals
    if field_value:
        if _type == "LEAD":
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
        elif _type == "DEAL":
            url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
        else:
            raise ValueError('UNIMPLEMENTED')
        data = {
            "data": [{**field_value}],
            "wf_trigger": "true"
        }
        headers = {"Authorization": "Zoho-oauthtoken " + zoho_v1.get_zoho_token()}
        try:
            # response = client.update_record(record_id=record_id, data=data)
            response = requests.put(url, json=data, headers=headers)
            logger.info(f'update_crm_field {_type} record_id {record_id}, {field_value}: {response.text}')
            response = zoho_v1.retry_put_zoho_with_new_token(response, url, data)

        except Exception as e:
            logger.exception(f'update_crm_field {_type} record_id {record_id}, {field_value} cause {e}')
            return None


@fake_zoho
def update_crm_field_lead(record_id, field, value):
    return update_crm_field(record_id, field, value, _type="LEAD")


@fake_zoho
def update_crm_field_deal(record_id, field, value):
    return update_crm_field(record_id, field, value, _type="DEAL")


@fake_zoho
def update_shipment_status(record_id, delivery_status, reason=''):
    raise ValueError('Unimplemented')
    # if delivery_status:
    #     data = {
    #         "data": [
    #             {
    #                 "Delivery_Status": delivery_status,
    #                 "Reason_1": reason,
    #             }
    #         ],
    #         "wf_trigger": "true"
    #     }
    #
    #     try:
    #         logger.info(f'update_shipment_status {record_id}')
    #         response = crm_client.deals.update_record(record_id=record_id, data=data)
    #         return response.text
    #     except Exception as e:
    #         logger.exception(f'update_shipment_status crm_id {record_id}, delivery_status {delivery_status} cause {e}')
    #         return None


@fake_zoho
def get_lead_owner(record_id):
    token = zoho_v1.get_zoho_token()
    crm_client = CRMClient(crm_token=token)
    try:
        lead_owner_id = crm_client.leads.get_lead_owner(record_id=record_id)
    except Exception:
        lead_owner_id = 3360854000000161021  # default Owner ELSA PM

    return lead_owner_id


@fake_zoho
def update_lead_payment_method(record_id, payment_method):
    return update_crm_field(record_id, 'Payment_method', payment_method, _type="LEAD")


@fake_zoho
def convert_lead_to_deal(record_id, payment_method, amount, deal_name, voucher_list):
    """
    Close Won a lead
    """
    update_lead_payment_method(record_id, payment_method)  # so that Contacts will
    # have online payment method and Sam can set contact payment method default to COD
    lead_owner_id = get_lead_owner(record_id)

    code = ', '.join(voucher_list)
    data = {
        "data": [
            {
                "overwrite": True,
                "assign_to": lead_owner_id,
                "notify_lead_owner": True,
                "Deals": {
                    "Payment_method": payment_method,
                    "Deal_Name": deal_name,
                    "Amount": int(amount),
                    "Code": str(code)
                }
            }
        ]
    }
    token = zoho_v1.get_zoho_token()
    crm_client = CRMClient(crm_token=token)
    try:
        response = crm_client.leads.convert_lead(record_id=record_id, data=data)
        logger.info(json.loads(response.text))
        if response.status_code == 200:
            deal_id = json.loads(response.text)['data'][0]['Deals']
            update_deal_on_zoho(deal_id, voucher_list)

        elif response.status_code == 202:
            if json.loads(response.text)['data'][0]['code'] == 'INVALID_DATA':
                msg = json.loads(response.text)
                logger.error(msg)

            elif json.loads(response.text)['data'][0]['code'] == 'ID_ALREADY_CONVERTED':
                logger.warning(f"{record_id} already converted. Create a new deal using copy leads")
                try:
                    searching = crm_client.leads.search_lead(converted='both',
                                                             criteria=f'crm_lead_id:equals:{record_id}')
                    if searching.status_code == 200:
                        data = json.loads(searching.text)['data'][0]
                        logger.info(f"Found record {record_id} on Converted Leads. Trying create a new Deal.....")
                        data_tracking_map: dict = lead_tracking_mapper(lead_dict_data=data)
                        deal_data = {
                            "data": [
                                {
                                    "Deal_Name": deal_name,
                                    "Payment_method": payment_method,
                                    "Amount": int(amount),
                                    "Code": str(code),
                                    **data_tracking_map
                                }]}
                        deal_response = crm_client.deals.create_deal(records=deal_data)
                        if deal_response.status_code == 201:
                            deal_id = json.loads(deal_response.text)['data'][0]["details"]["id"]
                            logger.info(f"Created new deal {deal_id} successfully, deal data: {deal_data}")
                            update_deal_on_zoho(deal_id, voucher_list)
                        else:
                            logger.error("Get an error when create new deal")

                except Exception as e:
                    raise e

    except Exception as e:
        logger.exception(f'convert_lead_to_deal lead_id {record_id}, deal_name {deal_name} cause {e}')


@fake_zoho
def update_lead_address(record_id, street, date, city='', district='', ward=''):
    token = zoho_v1.get_zoho_token()
    crm_client = CRMClient(crm_token=token)
    try:
        data = {
            "data": [{
                "Street": street,
                "Description": date,
                "City_new": city,  # Change api_name from "City_Th_nh_Ph" to "City_new"
                "District": district,
                "Ward": ward,
            }],
            "wf_trigger": "true"
        }
        response = crm_client.leads.update_record(record_id=record_id, data=data)
        logger.info(f"Updated for {record_id} with {response.text}")
    except:
        logger.exception(f"Failed saving lead (id {record_id})")


@fake_zoho
def update_deal_on_zoho(record_id, voucher_list, method='online'):
    """
    Close Won a deal
    """
    closing_date = pendulum.now().to_date_string()

    code = ', '.join(voucher_list)
    data = {
        "data": [
            {
                "Closing_Date": closing_date,
                "Stage": 'Closed Won',
                "Code": str(code)
            }
        ]
    }
    if method == 'cod':
        # Deal COD only closed manually
        data = {
            "data": [
                {
                    "Code": str(code)
                }
            ]
        }
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    headers = {"Authorization": "Zoho-oauthtoken " + zoho_v1.get_zoho_token()}

    try:
        # response = crm_client.deals.update_record(record_id=record_id, data=data)
        response = requests.put(url, json=data, headers=headers)
        response = zoho_v1.retry_put_zoho_with_new_token(response, url, data)
        logger.info(f"Updated for {record_id} with {response.text}")
    except Exception as e:
        logger.exception(f'update_deal_on_zoho deal_id {record_id} voucher_list {voucher_list} cause {e}')


@fake_zoho
def update_payment_deal_on_zoho(record_id, voucher_list, method):
    """
        Close Won a deal
        """
    closing_date = pendulum.now().to_date_string()
    code = ', '.join(voucher_list)
    data = {
        "data": [
            {
                "Closing_Date": closing_date,
                "Stage": 'Closed Won',
                "Code": str(code),
                "Payment_method": method,
            }
        ]
    }
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    headers = {"Authorization": "Zoho-oauthtoken " + zoho_v1.get_zoho_token()}
    try:
        # response = crm_client.deals.update_record(record_id=record_id, data=data)
        response = requests.put(url, json=data, headers=headers)
        response = zoho_v1.retry_put_zoho_with_new_token(response, url, data)
        logger.info(f"Updated for {record_id} with {response.text}")
    except Exception as e:
        logger.exception(f'update_payment_deal_on_zoho deal_id {record_id} voucher_list {voucher_list} cause {e}')


@fake_zoho
def get_contact_id_from_deal_zoho(record_id):
    token = zoho_v1.get_zoho_token()
    crm_client = CRMClient(crm_token=token)
    try:
        response = crm_client.deals.get_deal_by_deal_id(record_id=record_id,
                                                        fields=['Contact_Name'])
        contact_id = json.loads(response.text)['data'][0]['Contact_Name']['id']
    except Exception as e:
        logger.exception(f'get_contact_id_from_deal_zoho deal_id {record_id} cause {e}')
        contact_id = False
    return contact_id


def lead_tracking_mapper(lead_dict_data):
    if not isinstance(lead_dict_data, dict):
        raise ValueError('lead_dict_data must be dict')

    deal_out_put = {
        # TODO: Check deal out put key
        "Phone_number": lead_dict_data.get("Phone"),
        "Email": lead_dict_data.get("Email"),
        "Package": lead_dict_data.get("Package"),
        "Package_sold": lead_dict_data.get("Package_Name"),
        "Promotions": lead_dict_data.get("Promotions"),
        "Discount_Code": lead_dict_data.get("Discount_Code"),
        "Lead_Source": lead_dict_data.get("Lead_Source"),
        "UTM_Source": lead_dict_data.get("UTM_Source"),
        "UTM_Medium_1": lead_dict_data.get("UTM_Medium_1"),
        "UTM_Campaign": lead_dict_data.get("UTM_Campaign"),
        "UTM_Content": lead_dict_data.get("UTM_Content"),
        "UTM_Term": lead_dict_data.get("UTM_Content"),
        "campaign_id": lead_dict_data.get("campaign_id"),
        "adset_id": lead_dict_data.get("adset_id"),
        "ads_id": lead_dict_data.get("ads_id"),
        "GCLID_Field": lead_dict_data.get("GCLID_Field"),
        "FBCLID_Field": lead_dict_data.get("FBCLID_Field"),
        "crm_lead_id": lead_dict_data.get("crm_lead_id"),
        "Pick_up_address_N_i_l_y_h_ng": lead_dict_data.get("Street"),
        "Ward_Ph_ng_X1": lead_dict_data.get("Ward"),
        "District_Qu_n_Huya_n": lead_dict_data.get("District"),
        "City_Th_nh_Ph": lead_dict_data.get("City_new"),
    }

    return deal_out_put


def deal_tracking_mapper(deal_dict_data):
    if not isinstance(deal_dict_data, dict):
        raise ValueError('lead_dict_data must be dict')

    lead_out_put = {
        "Phone": deal_dict_data.get("Phone_number"),
        "Email": deal_dict_data.get("Email"),
        "Package_Name": deal_dict_data.get("Package_sold"),

    }
