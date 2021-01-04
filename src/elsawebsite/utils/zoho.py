import json
import logging
import random
import time
import uuid
from functools import wraps

import pendulum
import requests

from elsawebsite.elsa_dw.zoho.auth.token_handler import TokenHandler
# from elsawebsite.elsa_dw.zoho.crm.client import CRMClient
from elsawebsite.elsa_dw.zoho.crm.v2.client import CRMClient
from helper import profile as pf
from . import zoho_fake, zoho_v1
from .zoho_helpers import lead_tracking_mapper, get_fb_ad_info, search_email_from_redis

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


def crm_client_handler(refresh_token=False):
    if not refresh_token:
        crm_token = zoho_v1.get_zoho_token()
        crm_client = CRMClient(crm_token=crm_token)
    else:
        crm_token = zoho_v1.get_zoho_token(refresh=True)
        crm_client = CRMClient(crm_token=crm_token)
    return crm_client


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

    # url = "https://www.zohoapis.com/crm/v2/Leads"
    # headers = {"Authorization": "Zoho-oauthtoken " + str(token)}
    # response = requests.post(url=url, json=crm_insert_data, headers=headers)

    crm_client = CRMClient(crm_token=token)
    response = crm_client.leads.create_lead(data=crm_insert_data)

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
                    post_data={}, query_dict={}, order_info={}, cookie={}, **kwargs) -> str:

    LEAD_INFORMATION = {
        "Last_Name": post_data.get("name", name),
        "Phone": post_data.get("phone", phone),
        "Email": post_data.get("email", email),
        "Package": post_data.get("membership", membership),
        "Package_Name": order_info.get("Package_Name", ""),
        "Discount_Code": order_info.get("Discount_Code", ""),
        "Amount": order_info.get("Amount"),

    }

    TRACKING_PARAMETERS = {
        "Lead_Source": post_data.get("lead_source", "") or order_info.get("Lead_source", ""),
        "UTM_Medium_1": query_dict.get("utm_medium", "") or query_dict.get("facebook_adset", ""),
        "UTM_Source": query_dict.get("utm_source", "") or utm_source,
        "UTM_Campaign": query_dict.get("utm_campaign", ""),
        "UTM_Content": query_dict.get("utm_content", ""),
        "UTM_Term": query_dict.get("utm_term", ""),
        "campaign_id": query_dict.get("campaign_id", "") or query_dict.get("campaignid", ""),
        "adset_id": query_dict.get("adset_id", "") or query_dict.get("adgroupid", ""),
        "ads_id": query_dict.get("ads_id", "") or query_dict.get("adid", ""),
        "G_Keyword": query_dict.get(r"keyword", ""),
        "G_Matchtype": query_dict.get(r"matchtype", ""),
        "GCLID_Field": query_dict.get("gclid", ""),
        "FBCLID_Field": cookie.get("_fbc", ""),
        "fbp": cookie.get("_fbp", ""),
        "ga": cookie.get("_ga", ""),
        "gid": cookie.get("_gid", ""),
        "browser_id": cookie.get("browser_id", ""),
        "visits": cookie.get("visits", ""),
        "assess_status": query_dict.get("status", ""),
    }

    CUSTOMER_INSIGHTS = {
        "Age": post_data.get("Age", ""),
        "Need": post_data.get("Need", ""),
        "Job_Title": post_data.get("Job_Title", ""),
        "Why_ELSA": post_data.get("Why_ELSA", ""),
        "Gender": post_data.get("Gender", ""),
        "Children_Name": post_data.get("children_name", ""),
        "Children_Old": post_data.get("children_old", ""),
        "Agents": post_data.get("name_agents", ""),
        "Fanpages": post_data.get("name_fanpage", ""),
        "Note": post_data.get("Note", ""),
        "Lead_Detail": post_data.get("lead_detail", ""),
        "messenger_user_id": str(post_data.get("messenger_user_id", "")),
    }

    crm_insert_data = {
        "data": [
            {
                **kwargs,
                **LEAD_INFORMATION,
                **TRACKING_PARAMETERS,
                **CUSTOMER_INSIGHTS,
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

    # Mapping Facebook Ads
    """
    Split ad_id from ref. E.g: 'ad id: 23844365936110009'
    """
    if ad_id.__contains__('ad id'):
        ad_id = ad_id.replace('ad id: ', '')
        campaign_id, campaign_name, adset_id, adset_name, ads_id, ads_name = get_fb_ad_info(ad_id)
    else:
        campaign_id, campaign_name, adset_id, adset_name, ads_id, ads_name = ("",) * 6

    if not package or package == "":
        package = "lifetime_membership"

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
                "Amount": int(amount),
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


@fake_zoho
def get_client_info(record_id):
    client_info = {}
    try:
        json_response = get_deal_from_deal_zoho(record_id=record_id)
        logger.info(f"get_client_info(): getting record ID {record_id} - response {json_response}")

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
        msg = f"get_client_info(): getting record ID {record_id} from zoho failed: {str(e)}"
        logger.exception(msg)
        raise ValueError(msg)

    return client_info


@fake_zoho
def get_lead_by_lead_id(lead_id):
    """
    Returns the informations for single deal by lead id.
    If the lead has been converted, will search in Converted Leads Module
    """
    try:
        crm_client = crm_client_handler(refresh_token=False)
        response = crm_client.leads.get_lead_by_lead_id(record_id=lead_id)

        if response.status_code == 401:
            crm_client = crm_client_handler(refresh_token=True)
            response = crm_client.leads.search_lead(criteria=f'crm_lead_id:equals:{lead_id}')
            return response.text

        elif response.status_code == 200:
            return response.text

        elif response.status_code == 204:
            logger.warning(f"Record {lead_id} was converted/deleted, try to search on Converted Lead")
            response = crm_client.leads.search_lead(criteria=f'crm_lead_id:equals:{lead_id}')
            return response.text

        else:
            raise ValueError(f"Get an error when search lead, record {lead_id}")

    except Exception as ex:
        logger.error(ex)
        raise ex


@fake_zoho
def get_deal_from_deal_zoho(record_id):
    try:
        crm_client = crm_client_handler(refresh_token=False)
        response = crm_client.deals.get_deal_by_deal_id(record_id=record_id)

        if response.status_code == 401:
            crm_client = crm_client_handler(refresh_token=True)
            response = crm_client.deals.get_deal_by_deal_id(record_id=record_id)
            deal_info = json.loads(response.text)['data'][0]

        elif response.status_code == 200:
            deal_info = json.loads(response.text)['data'][0]
        else:
            raise ValueError(f"Get an error when get deal, record {record_id}")
    except Exception:
        deal_info = {}
    return deal_info


def get_lead_from_deal_zoho(record_id='', deal_info={}):
    if not deal_info:
        deal_info = get_deal_from_deal_zoho(record_id)
    return deal_info.get('crm_lead_id')


@fake_zoho
def get_info_from_contact_zoho(contact_id):
    try:
        crm_client = crm_client_handler(refresh_token=False)
        response = crm_client.contacts.get_contact_by_contact_id(contact_id)
        if response.status_code == 401:
            crm_client = crm_client_handler(refresh_token=True)
            response = crm_client.contacts.get_contact_by_contact_id(contact_id)
            info = json.loads(response.text)['data'][0]
        elif response.status_code == 200:
            info = json.loads(response.text)['data'][0]
        else:
            raise ValueError(f"Get an error when get contact, record {contact_id}")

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
    # raise ValueError('Unimplemented')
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
    try:
        crm_client = crm_client_handler(refresh_token=False)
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

    try:
        crm_client = crm_client_handler(refresh_token=False)
        response = crm_client.leads.convert_lead(record_id=record_id, data=data)
        logger.info(json.loads(response.text))

        if response.status_code == 401:
            logger.warning("convert_lead_to_deal::: Invalid token, refresh new one...")
            crm_client = crm_client_handler(refresh_token=True)
            response = crm_client.leads.convert_lead(record_id=record_id, data=data)
            deal_id = json.loads(response.text)['data'][0]['Deals']
            update_deal_on_zoho(deal_id, voucher_list)

        elif response.status_code == 200:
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
        crm_client = crm_client_handler(refresh_token=False)
        response = crm_client.leads.update_record(record_id=record_id, data=data)

        if response.status_code == 401:
            crm_client = crm_client_handler(refresh_token=True)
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
        crm_client = crm_client_handler(refresh_token=False)
        response = crm_client.deals.update_deal_info()
        response = requests.put(url, json=data, headers=headers)
        response = zoho_v1.retry_put_zoho_with_new_token(response, url, data)
        logger.info(f"Updated for {record_id} with {response.text}")
    except Exception as e:
        logger.exception(f'update_payment_deal_on_zoho deal_id {record_id} voucher_list {voucher_list} cause {e}')


@fake_zoho
def get_contact_id_from_deal_zoho(record_id):
    try:
        crm_client = crm_client_handler(refresh_token=False)
        response = crm_client.deals.get_deal_by_deal_id(record_id=record_id,
                                                        fields=['Contact_Name'])
        if response.status_code == 200:
            contact_id = json.loads(response.text)['data'][0]['Contact_Name']['id']

        elif response.status_code == 401:
            crm_client = crm_client_handler(refresh_token=True)
            response = crm_client.deals.get_deal_by_deal_id(record_id=record_id,
                                                            fields=['Contact_Name'])
            contact_id = json.loads(response.text)['data'][0]['Contact_Name']['id']

    except Exception as e:
        logger.exception(f'get_contact_id_from_deal_zoho deal_id {record_id} cause {e}')
        contact_id = False
    return contact_id
