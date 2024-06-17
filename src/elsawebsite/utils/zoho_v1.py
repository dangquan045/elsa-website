import datetime
import time
import random
import uuid
import json
from contextlib import contextmanager
from functools import wraps

import requests
import logging

from django.conf import settings

from zohoelsa.models import Token
from elsawebsite.exception import RefreshTokenError
from . import zoho_fake

# from airflow.utils.log.logging_mixin import LoggingMixin
# logger = LoggingMixin(__name__).log
logger = logging.getLogger(__name__)
logger.info('helo')
__all__ = ['get_zoho_token', 'refresh_token', 'get_lead_by_lead_id', 'get_deal_from_deal_zoho',
           'get_info_from_contact_zoho',
           'get_client_info', 'convert_lead_to_deal', 'update_payment_deal_on_zoho', 'get_contact_id_from_deal_zoho',
           'update_deal_on_zoho', 'update_crm_fields']


def fake_zoho(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            crm_id = args[0]
            if 'NONZOHO' in crm_id:
                method_to_call = getattr(zoho_fake, str(func.__name__))
                return method_to_call(*args, **kwargs)

            return func(*args, **kwargs)
        except Exception as e:
            logger.exception(f'FAKE ZOHO exception {str(e)} {args}')
            pass

    return wrapper


def refresh_token():
    CLIENT_ID = settings.ZOHO_CLIENT_ID
    CLIENT_SECRET = settings.ZOHO_CLIENT_SECRET
    REFRESH_TOKEN = settings.ZOHO_REFRESH_TOKEN
    URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
          "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
    response = requests.post(URL)
    logger.info('Hit refresh token: %s' % response.text)
    print('Hit refresh token: %s' % response.text)
    try:
        ACCESS_TOKEN = json.loads(response.text)["access_token"]
    except Exception as e:
        logger.exception('refresh_token')
        # TODO: handle error here (the most serious is code invalid (REFRESH_TOKEN is expired)
        raise RefreshTokenError('Can not get access token, to know reasons, search log with keyword: refresh_token')
    return ACCESS_TOKEN


last_token = None
refresh_token_attempts = []


def get_zoho_token(refresh=False):
    """
    avoid concurrent request call it too much at the expired time
    :param refresh: if true, call api refresh token
    :return: zoho api access token
    """
    global refresh_token_attempts
    if len(refresh_token_attempts) > 0:
        while len(refresh_token_attempts) > 0:
            logger.info('waiting for refreshing zoho token')
            time.sleep(random.random())
        logger.info('finish waiting for refreshing zoho token')
        return get_zoho_token_v0()

    refresh_token_attempts.append(1)
    logger.info('attempt refresh zoho token')
    try:
        return get_zoho_token_v0(refresh=refresh)
    finally:
        refresh_token_attempts.clear()
        logger.info('refresh zoho token finish')


def get_zoho_token_v0(refresh=False):
    global last_token
    try:
        if not last_token:
            last_token = Token.objects.last()
        if refresh or last_token.is_expired():
            last_token.access_token = refresh_token()
            last_token.save()
            last_token = Token.objects.last()
        return last_token.access_token
    except RefreshTokenError as e:
        raise e
    except:
        try:
            last_token = Token(access_token=refresh_token())
            last_token.save()
            return last_token.access_token
        except RefreshTokenError as e:
            raise e
        except:
            return refresh_token()


def create_lead_crm(name, phone, email, lead_source, membership,
                    facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='', gclid_field='',
                    city='', district='', ward='',
                    post_data: dict = {},
                    query_dict: dict = {},
                    order_info: dict = {},
                    **kwargs):
    # logger.info(f"POST_DATA::: {post_data}")
    # logger.info(f"QUERY_DICT::: {query_dict}")
    # logger.info(f"ORDER_INFO::: {order_info}")
    # logger.info(f"GCLID_FIELD::: {gclid_field}")
    # logger.info(f"KWARGS:::: {kwargs}")
    print(name, phone, email, lead_source, membership)
    UNDEFINED_VALUE = "Undefined"

    """
    Prefix
    c: common
    f: facebook ads
    g: google ads
    """

    # TODO: Load CRM_METADATA from dw_apis_core module later.
    # Normalize the utm_medium key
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
    c_assess_status = query_dict.get("status")

    c_gender = post_data.get("Gender")
    c_job_title = post_data.get("Job_Title")
    c_why_elsa = post_data.get("Why_ELSA")
    c_age = post_data.get("Age")
    c_need = post_data.get("Need")
    c_children_name = post_data.get("children_name")
    c_children_old = post_data.get("children_old")
    c_name_agents = post_data.get("name_agents")
    c_name_fanpage = post_data.get("name_fanpage")
    c_note = post_data.get("note")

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

    url = "https://www.zohoapis.com/crm/v2/Leads"
    headers = {"Authorization": "Zoho-oauthtoken " + get_zoho_token()}
    #  SANDBOX ONLY::: URL: https://crmsandbox.zoho.com
    # headers = {"Authorization": "Zoho-oauthtoken " +
    #                             "1000.35d35de6cae55c5c25b9cbada4dcd63e.04e219cdbb03758c169ec3221f27b1d4"}

    data = {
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
                "Lead_Detail": c_note,
                "City": city,
                "District": district,
                "Ward": ward,
            }
        ]
    }

    response = requests.post(url, json=data, headers=headers)
    logger.info("Sync lead to ZohoCRM. URL: {} Data: {} headers: {} response.text: {}".format(
        url, data, response.headers, response.text))

    json_data = json.loads(response.text)["data"][0]
    print(json_data)
    return json_data['details']['id']


@fake_zoho
def get_client_info(record_id):
    token = get_zoho_token()
    client_info = {}
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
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
    token = get_zoho_token()
    url = "https://www.zohoapis.com/crm/v2/Leads/" + lead_id
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    response = requests.get(url, headers=headers)
    return response.text

@fake_zoho
def search_deal_by_lead_id(lead_id):
    token = get_zoho_token()
    url = f"/crm/v2/Deals/search?page=1&per_page=200&criteria=crm_lead_id:equals:{lead_id}"
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    response = requests.get(url, headers=headers)
    return response.text


@fake_zoho
def get_deal_from_deal_zoho(record_id):
    token = get_zoho_token()
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
        logger.info(f'Get deal {record_id}: {response.status_code} {response.headers} {response.text}')
        deal_info = json.loads(response.text)['data'][0]
    except Exception as e:
        # TODO: retry 3 times
        logger.exception(f'get_deal_from_deal_zoho({record_id})')
        deal_info = {}
    return deal_info


@fake_zoho
def get_lead_from_deal_zoho(record_id='', deal_info={}):
    if not deal_info:
        deal_info = get_deal_from_deal_zoho(record_id)
    return deal_info.get('crm_lead_id')


def get_info_from_contact_zoho(contact_id):
    token = get_zoho_token()
    url = "https://www.zohoapis.com/crm/v2/Contacts/" + contact_id + "?fields=Email,Phone,Full_Name"
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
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


def get_data_from_deal_v0(crm_id):
    deal_info = get_deal_from_deal_zoho(crm_id)
    if deal_info:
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
        voucher = deal_info.get('Code', '')
        voucher_list = [voucher] if voucher and voucher != 'None' else []
        lead_id = deal_info.get('crm_lead_id')
        return lead_source, amount, currency, voucher_list, lead_id
    return None


def get_data_from_deal(crm_id):
    deal_info = get_deal_from_deal_zoho(crm_id)
    return extract_deal_info_for_sms(crm_id, deal_info)


def get_amount_from_deal(crm_id):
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
        discount_code = deal_info.get('Discount_Code_Selling_Price')
        return code, amount, name, email, phone, membership, crm_id, stage, discount_code
    return None


updating = []


@contextmanager
def wait_for_other_zoho_request_v1(fun_name='zoho request'):
    global updating
    count = 0
    while len(updating) > 14:  # allow 15 request at once
        _ = random.random()
        count += _
        if round(count) % 60 == 1:
            logger.info(f'waiting {count} for other {fun_name}, list ids: {updating}')
        time.sleep(_)

    new_id = str(uuid.uuid4())
    updating.append(new_id)
    try:
        yield
    finally:
        updating.remove(new_id)


is_updating = False


def wait_for_other_zoho_request_v0(url, data, headers, fun_name='zoho request'):
    global is_updating
    count = 0
    while is_updating:
        _ = random.random()
        count += _
        if round(count) % 60 == 1:
            logger.info(f'waiting {count} for other {fun_name}')
        time.sleep(_)

    is_updating = True
    try:
        return requests.put(url, json=data, headers=headers)
    finally:
        is_updating = False


def retry_put_zoho_with_new_token(response, url, data):
    try:
        if response.json()['code'] == 'INVALID_TOKEN':
            logger.info('ZOHO INVALID_TOKEN -> REFRESHING TOKEN')
            headers = {"Authorization": "Zoho-oauthtoken " + get_zoho_token(refresh=True)}
            # return wait_for_other_zoho_request_v0(url, data, headers, fun_name='retry_put_zoho_with_new_token')
            # ----- using context manager
            with wait_for_other_zoho_request_v1(fun_name='retry_put_zoho_with_new_token'):
                return requests.put(url, json=data, headers=headers)
    except:
        pass
    return response


@fake_zoho
def update_crm_field(crm_id, field, value, _type="LEAD", zoho_access_token=''):
    if not zoho_access_token:
        zoho_access_token = get_zoho_token()
    if value:
        if _type == "LEAD":
            url = "https://www.zohoapis.com/crm/v2/Leads/" + crm_id
        elif _type == "DEAL":
            url = "https://www.zohoapis.com/crm/v2/Deals/" + crm_id
        else:
            raise ValueError('UNIMPLEMENTED')
        data = {
            "data": [
                {
                    field: value,
                }
            ],
            "wf_trigger": "true"
        }
        headers = {"Authorization": "Zoho-oauthtoken " + zoho_access_token}
        try:
            response = requests.put(url, json=data, headers=headers)
            logger.info(f'update_crm_field {_type} crm_id {crm_id}, {field} {value}: {response.text}')
            response = retry_put_zoho_with_new_token(response, url, data)
            return response.text
        except Exception as e:
            # raise e
            logger.exception(f'update_crm_field {_type} crm_id {crm_id}, {field} {value}')
            return None


@fake_zoho
def update_crm_fields(crm_id, field_value, _type="LEAD", zoho_access_token='', all_data={}):
    if not zoho_access_token:
        zoho_access_token = get_zoho_token()
    if field_value:
        if _type == "LEAD":
            url = "https://www.zohoapis.com/crm/v2/Leads/" + crm_id
        elif _type == "DEAL":
            url = "https://www.zohoapis.com/crm/v2/Deals/" + crm_id
        else:
            raise ValueError('UNIMPLEMENTED')
        data = {
            "data": [
                {
                    **field_value,
                }
            ],
            "wf_trigger": "true"
        }
        headers = {"Authorization": "Zoho-oauthtoken " + zoho_access_token}
        try:
            response = requests.put(url, json=data, headers=headers)
            logger.info(f'update_crm_field {_type} crm_id {crm_id}, {field_value}: {response.text}')
            response = retry_put_zoho_with_new_token(response, url, data)
            return response.text
        except Exception as e:
            # raise e
            logger.exception(f'update_crm_field {_type} crm_id {crm_id}, {field_value}')
            return None


@fake_zoho
def update_crm_field_lead(crm_id, field, value, zoho_access_token=''):
    return update_crm_field(crm_id, field, value, _type="LEAD", zoho_access_token=zoho_access_token)


@fake_zoho
def update_crm_field_deal(crm_id, field, value, zoho_access_token=''):
    return update_crm_field(crm_id, field, value, _type="DEAL", zoho_access_token=zoho_access_token)


@fake_zoho
def update_shipment_status(crm_id, delivery_status, reason='', zoho_access_token=''):
    if not zoho_access_token:
        zoho_access_token = get_zoho_token()
    if delivery_status:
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
            logger.info(f'update_shipment_status {crm_id}')
            with wait_for_other_zoho_request_v1(fun_name='update_shipment_status'):
                response = requests.put(url, json=data, headers=headers)
            response = retry_put_zoho_with_new_token(response, url, data)
            return response.text
        except:
            logger.exception(f'update_shipment_status crm_id {crm_id}, delivery_status {delivery_status}')
            return None


@fake_zoho
def get_lead_owner(record_id):
    token = get_zoho_token()
    url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id + "?fields=Owner"
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    response = requests.get(url, headers=headers)
    try:
        lead_owner_id = json.loads(response.text)['data'][0]['Owner']['id']
    except Exception as e:
        lead_owner_id = 3360854000000161021  # default Owner ELSA PM
    return lead_owner_id


@fake_zoho
def update_lead_payment_method(record_id, payment_method):
    return update_crm_field(record_id, 'Payment_method', payment_method, _type="LEAD")


@fake_zoho
def convert_lead_to_deal(record_id, payment_method, amount, deal_name, voucher_list, **kwargs):
    """
    Close Won a lead
    """
    update_lead_payment_method(record_id, payment_method)  # so that Contacts will
    # have online payment method and Sam can set contact payment method default to COD
    lead_owner_id = get_lead_owner(record_id)
    token = get_zoho_token()
    url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id + "/actions/convert"

    now = datetime.datetime.now()
    closing_date = now.strftime("%Y-%m-%d")
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    code = ', '.join(voucher_list)
    data = {
        "data": [
            {
                "overwrite": True,
                "assign_to": lead_owner_id,
                # "Contacts": {
                #     "Payment method": payment_method,
                # },
                "Deals": {
                    "Payment_method": payment_method,
                    "Deal_Name": deal_name,
                    "Closing_Date": closing_date,
                    "Stage": 'Closed Won',
                    "Amount": int(amount),
                    "Code": str(code)
                }
            }
        ]
    }
    try:
        response = requests.post(url, json=data, headers=headers)
        deal_id = json.loads(response.text)['data'][0]['Deals']
        update_deal_on_zoho(deal_id, voucher_list)
    except Exception as e:
        logger.exception(f'convert_lead_to_deal lead_id {record_id}, deal_name {deal_name}')
    return True


@fake_zoho
def update_lead_address(record_id, street, date, city='', district='', ward=''):
    try:
        oauth_token = get_zoho_token()
        headers = {"Authorization": "Zoho-oauthtoken " + oauth_token}
        url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
        data = {
            "data": [{
                "Street": street,
                "Description": date,
                # "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                "City_new": city,  # Change api_name from "City_Th_nh_Ph" to "City_new"
                "District": district,
                "Ward": ward,
            }],
            "wf_trigger": "true"
        }
        response = requests.put(url, json=data, headers=headers)
        response = retry_put_zoho_with_new_token(response, url, data)
    except:
        logger.exception(f"Failed saving lead (id {record_id})")


@fake_zoho
def update_lead_street(record_id, street):
    """Old, review and drop"""
    url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id

    oauth_token = get_zoho_token()
    headers = {"Authorization": "Zoho-oauthtoken " + oauth_token}
    data = {
        "data": [{"Street": street, }],
        "wf_trigger": "true"
    }
    response = requests.put(url, json=data, headers=headers)
    response = retry_put_zoho_with_new_token(response, url, data)
    logger.info("Zoho update_lead_street response.text: %s" % response.text)
    return response.text


@fake_zoho
def update_deal_on_zoho(record_id, voucher_list, method='online'):
    """
    Close Won a deal
    """
    token = get_zoho_token()
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    now = datetime.datetime.now()
    closing_date = now.strftime("%Y-%m-%d")
    headers = {"Authorization": "Zoho-oauthtoken " + token}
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
    try:
        response = requests.put(url, json=data, headers=headers)
        response = retry_put_zoho_with_new_token(response, url, data)
    except Exception as e:
        logger.exception(f'update_deal_on_zoho deal_id {record_id} voucher_list {voucher_list}')
    return True


@fake_zoho
def update_payment_deal_on_zoho(record_id, voucher_list, method):
    """
    Close Won a deal
    """
    token = get_zoho_token()
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    now = datetime.datetime.now()
    closing_date = now.strftime("%Y-%m-%d")
    headers = {"Authorization": "Zoho-oauthtoken " + token}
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
    try:
        response = requests.put(url, json=data, headers=headers)
        response = retry_put_zoho_with_new_token(response, url, data)
    except Exception as e:
        logger.exception(f'update_payment_deal_on_zoho deal_id {record_id} voucher_list {voucher_list}')
        return False
    return True


@fake_zoho
def get_contact_id_from_deal_zoho(record_id):
    token = get_zoho_token()
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id + "?fields=Contact_Name"
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
        contact_id = json.loads(response.text)['data'][0]['Contact_Name']['id']
    except Exception as e:
        logger.exception(f'get_contact_id_from_deal_zoho deal_id {record_id}')
        contact_id = False
    return contact_id
