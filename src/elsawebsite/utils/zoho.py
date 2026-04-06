import json
import logging
import random
import time
import uuid
from functools import wraps

import pendulum
from elsawebsite.utils import s3

from elsawebsite.elsa_dw.zoho.auth.token_handler import TokenHandler
from elsawebsite.elsa_dw.zoho.auth import token_updater
from elsawebsite import settings
from elsawebsite.elsa_dw.zoho.crm.v6.client import CRMClient
from helper import profile as pf
from . import zoho_fake, zoho_v1, zoho_helpers
# from .zoho_helpers import lead_tracking_mapper, get_fb_ad_info, save_maillist_to_db, is_disposable

logger = logging.getLogger(__name__)
token_updater.zoho_token_updater()
zoho_helpers.save_maillist_to_db()
PACAKGES = [
    "lifetime_membership",
    "two_years_credit",
    "one_year_credit",
    "six_months_credit",
    "three_months_credit",
    "one_month_credit",
    "oxford_starter",
    "oxford_elementary",
    "oxford_pre_intermediate",
    "oxford_intermediate",
    "oxford_upper_intermediate",
    "oxford_advanced",
    "oxford_all_books",
    "K12_BOOK_1",
    "K12_BOOK_2",
    "K12_BOOK_3",
    "K12_BOOK_6",
    "K12_BOOK_7",
    "K12_BOOK_10",
    "yola_code_1y",
]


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


def token_handler(refresh=False):
    if not refresh:
        return TokenHandler().token_controller()
    else:
        return TokenHandler().refresh_access_token()


def crm_client_handler(refresh=False):
    crm_token = token_handler(refresh=refresh)
    crm_client = CRMClient(crm_token=crm_token)
    return crm_client


def create_lead_handler(crm_insert_data):
    token = token_handler()
    crm_client = CRMClient(crm_token=token)
    response = crm_client.LEADS.create_lead(data=crm_insert_data)

    if response.status_code == 201:
        response_json = json.loads(response.text)

        crm_id = response_json["data"][0]["details"]["id"]
        logger.info("Sync lead to ZohoCRM. Data: {} crm_id: {}".format(
            crm_insert_data, crm_id))
        return crm_id

    elif response.status_code == 401 and json.loads(response.text)["code"] == "INVALID_TOKEN":
        logger.error(f"An error occurred while creating new Lead, trying new one")
        time.sleep(random.random())
        TokenHandler().refresh_access_token()
        return None
    # TODO: else status_code == 401 with another response codes
    else:
        msg = f"An error occurred while creating new Lead, can not refresh token::: {response.text}"
        logger.error(msg)
        return None


def break_quantity_memberships(membership):
    _memberships = membership.split(' and ')
    memberships = {}
    for _ in _memberships:
        info = _.split(' x ')
        number, name = info if len(info) > 1 else (1, info[0])
        memberships[name] = int(number)
    return memberships


def break_quantity_package_sold(package_sold):
    if not package_sold:
        return {}
    _memberships = package_sold.split(' + ')
    memberships = {}
    for _ in _memberships:
        info = _.lower().split(' x ')
        number, name = info if len(info) > 1 else (1, info[0])
        memberships[name] = int(number)
    return memberships


def is_quantity(membership):
    memberships = break_quantity_memberships(membership)
    quantity = sum(memberships.values())
    return quantity > 1 or '1 x ' in membership


def parse_quantity_package(membership, amount_dict):
    """
    membership: "2 x one_year_credit and 1 x lifetime_membership"
    amount_dict: {'one_year_credit': 895, 'lifetime_membership': 1499}
    """
    _membership = break_quantity_memberships(membership)
    quantity_dict = {}
    for k in _membership.keys():
        quantity_dict[k + "_quantity"] = int(_membership[k]) if k in PACAKGES else str(_membership[k])
        quantity_dict[k + "_amount"] = int(amount_dict[k]) if k in PACAKGES else str(amount_dict[k])
    # # This line return {'lifetime_membership_quantity': 1, 'two_years_credit_quantity': 0, }
    # _quantity_dict = {k + "_quantity": _membership.get(k, None) for k in PACAKGES}
    # _quantity_dict = {k: v for k, v in _quantity_dict.items() if v is not None}
    #
    # # This line return {'one_year_credit': 1790, 'lifetime_membership': 1499}
    # # _multiply_amount: dict = {k: _membership[k] * amount_dict[k] for k in _membership}
    # _multiply_amount: dict = {k: amount_dict[k] for k in _membership}  # already multiplied
    # # This line return {'lifetime_membership_amount': 1499, 'one_year_credit_amount': 1790}
    # _multiply_amount: dict = {k+"_amount": _multiply_amount.get(k, None) for k in PACAKGES}
    # _multiply_amount = {k: v for k, v in _multiply_amount.items() if v is not None}

    # quantity_dict = {
    #     **_quantity_dict,
    #     **_multiply_amount
    # }

    return quantity_dict


@fake_zoho
def create_lead_crm(name, phone, email, lead_source, membership,
                    post_data={}, query_dict={}, order_info={}, cookie={}, **kwargs) -> str:
    # TODO: combo info
    email = post_data.get("email", email)
    _name = post_data.get("name", name)
    last_name = _name + "---BLOCKED-EMAIL" if zoho_helpers.is_disposable(email) else _name

    QUANTITY_PACKAGE = {
        "quantity_package": membership,
    }
    SUBFORM_DATA = {
        "Order_Information" : []
    }

    quantity_check = is_quantity(QUANTITY_PACKAGE["quantity_package"])
    amount_dict = order_info.get('amount_dict', {})
    quantity_dict = break_quantity_memberships(membership)
    is_upgrade = kwargs.get("is_upgrade", False)

    logger.info(f"amount_dict::: {amount_dict} >>> quantity_dict::: {quantity_dict}")
    package_data = s3.get_subform_packages()
    if not package_data:
        raise ValueError("No package data from json!")
    for package_name, amount in amount_dict.items():
        quantity = quantity_dict.get(package_name)
        _amount = amount / quantity
        pre_data = {
            "Created_By": "ELSA VIETNAM",
            "Package_Name": package_data.get(package_name),
            "Price": round(_amount, 2),
            "Quantity": quantity,
            "Total_Amount": amount
        }
        SUBFORM_DATA["Order_Information"].append(pre_data)

    if quantity_check:
        QUANTITY_PACKAGE = {
            **QUANTITY_PACKAGE,
            **parse_quantity_package(membership, amount_dict)
        }
        logger.info(f'Quantity DEBUG {phone}:: {QUANTITY_PACKAGE}')

    # The total E3 expected to sell, default = 1
    total_e3: int = sum(break_quantity_memberships(membership).values()) if quantity_check else 1

    LEAD_INFORMATION = {
        "Last_Name": last_name,
        "Phone": post_data.get("phone", phone),
        "Email": email,
        "Package": membership,
        "package_payment": membership,
        "total_e3": total_e3,
        "Package_Name": order_info.get("Package_Name", "")[0:120],
        "Discount_Code_Selling_Price": order_info.get("Discount_Code", ""),
        "Amount": order_info.get("Amount"),
        "combo_id": order_info.get("combo"),
        "combo_name": order_info.get("combo_name"),
    }
    if is_upgrade:
        LEAD_INFORMATION["Claim_amount"] = kwargs.get("Amount")
    user_agent = cookie.get("user_agent", "")
    if len(user_agent) > 255:
        user_agent = user_agent[0:255]

    TRACKING_PARAMETERS = {
        "Lead_Source": post_data.get("lead_source") or order_info.get("Lead_Source") or lead_source,
        "UTM_Medium_1": query_dict.get("utm_medium") or post_data.get("utm_medium") or "",
        "UTM_Source": query_dict.get("utm_source") or post_data.get("utm_source") or "",
        "Source_List": query_dict.get("utm_source") or post_data.get("utm_source") or "",
        "UTM_Campaign": query_dict.get("utm_campaign") or post_data.get("utm_campaign") or "",
        "UTM_Content": query_dict.get("utm_content") or post_data.get("utm_content") or "",
        "UTM_Term": query_dict.get("utm_term") or post_data.get("utm_term") or "",
        "campaign_id": query_dict.get("campaign_id", "") or query_dict.get("campaignid", ""),
        "adset_id": query_dict.get("adset_id", "") or query_dict.get("adgroupid", ""),
        "ads_id": query_dict.get("ads_id", "") or query_dict.get("adid", ""),
        "placement": query_dict.get("placement", ""),
        "G_Keyword": query_dict.get(r"keyword", ""),
        "G_Matchtype": query_dict.get(r"matchtype", ""),
        "GCLID_Field": query_dict.get("gclid", ""),
        "FBCLID_Field": cookie.get("_fbc", ""),
        "fbp": cookie.get("_fbp", ""),
        "ga": cookie.get("_ga", ""),
        "gid": cookie.get("_gid", ""),
        "browser_id": cookie.get("browser_id", ""),
        "visits": cookie.get("visits", ""),
        "user_agent": user_agent,
        "user_ip": cookie.get("user_ip", ""),
        "assess_status": query_dict.get("status", ""),
        "blog_author": post_data.get("blog_author") or query_dict.get("blog_author", ""),
        "Referrer_URL": post_data.get("referrer-url", ""),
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
        "Demand": post_data.get("demand", ""),
        "Lead_Detail": post_data.get("lead_detail", ""),
        "messenger_user_id": str(post_data.get("messenger_user_id", "")),
        "video_challenge": post_data.get("video_challenge", ""),
        "yob": post_data.get("yob", ""),
        "school": post_data.get("school", ""),
        "Street": post_data.get("Street", ""),
        "DOB1": post_data.get("DOB", ""),
        "Landing_Page": post_data.get("landing_page", ""),
        "affiliate_id": post_data.get("affiliate_id", ""),
        "invite_id": post_data.get("invite_id", ""),
        "Old_Package": post_data.get("old_package", ""),
        "Country": post_data.get("country", ""),
        "Site_code": post_data.get("site_code", ""),
    }

    crm_insert_data = {
        "data": [
            {
                **LEAD_INFORMATION,
                **TRACKING_PARAMETERS,
                **CUSTOMER_INSIGHTS,
                **QUANTITY_PACKAGE,
                **SUBFORM_DATA,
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
        logger.exception(f'create crm lead fail {post_data}')
        raise e


# @pf.logger_args
def create_chatbot_lead(last_name: str, phone_number: str, email: str, amount: int,
                        package: str, ad_id: str, source: str, chat_type: str,
                        level: str, promotion: str, plugin: str, messenger_user_id: str,
                        street='', ward='', district='', city='', note='',
                        ) -> str:

    _name = last_name
    _name = _name[0:80]
    last_name = _name + "---BLOCKED-EMAIL" if zoho_helpers.is_disposable(email) else _name

    # Mapping Facebook Ads
    """
    Split ad_id from ref. E.g: 'ad id: 23844365936110009'
    """
    if ad_id.__contains__('ad id'):
        ad_id = ad_id.replace('ad id: ', '')
        campaign_id, campaign_name, adset_id, adset_name, ads_id, ads_name = zoho_helpers.get_fb_ad_info(ad_id)
    else:
        campaign_id, campaign_name, adset_id, adset_name, ads_id, ads_name = ("",) * 6

    if not package or package == "":
        package = "lifetime_membership"

    if chat_type == 'ManyChat':
        lead_source = 'ManyChat'

    elif chat_type == 'Chatfuel':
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
    else:
        lead_source = 'Undefined'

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
                "Source_List": "Facebook_",
                "UTM_Medium_1": campaign_name,
                "UTM_Campaign": adset_name,
                "UTM_Content": ads_name,
                "UTM_Term": "Chatfuel",
                "campaign_id": campaign_id,
                "adset_id": adset_id,
                "ads_id": ads_id,
                "messenger_user_id": messenger_user_id,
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
        # client_info["package"] = package_sold_to_membership(json_response['Package_sold'])
        client_info["package"] = get_membership(json_response)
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

    return client_info

@fake_zoho
def cache_get_lead_by_lead_id(lead_id):

    cache_key = f'{settings.CRM_LEAD_CACHE_KEY_PREFIX}_{lead_id}'
    is_exist_cache = s3.is_exist(cache_key)

    if is_exist_cache:
        cache_lead_info = s3.get_cache_string(cache_key)
        crm_lead_info = json.loads(cache_lead_info).get("data", [])
        if crm_lead_info:
            return cache_lead_info

    lead_info = get_lead_by_lead_id(lead_id)
    if not lead_info:
        return None
    crm_lead_info = json.loads(lead_info).get("data", [])
    if not crm_lead_info:
        return None
    ttl = 300
    s3.set_cache_string(cache_key, lead_info, ttl)
    logger.info(f"lead record {lead_id} cached.")
    return lead_info

@fake_zoho
def get_lead_by_lead_id(lead_id):
    """
    Returns the informations for single deal by lead id.
    If the lead has been converted, will look on the Converted Leads Module
    """
    try:
        crm_client = crm_client_handler()
        response = crm_client.LEADS.get_lead_by_lead_id(record_id=lead_id)

        if response.status_code == 401:
            crm_client = crm_client_handler(refresh=True)
            response = crm_client.LEADS.search_lead(criteria=f'crm_lead_id:equals:{lead_id}')
            return response.text

        elif response.status_code == 200:
            return response.text

        elif response.status_code == 204:
            logger.warning(f"Record {lead_id} was converted/deleted, try to look on the Converted Lead Module")
            response = crm_client.LEADS.search_lead(criteria=f'crm_lead_id:equals:{lead_id}')
            return response.text

        else:
            raise ValueError(f"Get an error when search lead, record {lead_id} {response.status_code} {response.text}")

    except Exception as ex:
        logger.exception(f'Get an error when search lead, record {lead_id}')
        raise ex

@fake_zoho
def search_deal_by_lead_id(lead_id):
    """
    Returns the informations for single deal by lead id.
    If the lead has been converted, will look on the Converted Leads Module
    """
    try:
        crm_client = crm_client_handler()
        response = crm_client.DEALS.search_deal(criteria=f'crm_lead_id:equals:{lead_id}')

        if response.status_code == 200:
            return response.text
        else:
            raise ValueError(f"Get an error when search lead, record {lead_id} {response.status_code} {response.text}")

    except Exception as ex:
        logger.exception(f'Get an error when search contact by lead id, record {lead_id}')
        raise ex

@fake_zoho
def cache_get_deal_from_deal_zoho(record_id):
    cache_key = f'{settings.CRM_DEAL_CACHE_KEY_PREFIX}_{record_id}'
    is_exist_cache = s3.is_exist(cache_key)

    if is_exist_cache:
        cache_deal_info = s3.get_cache_string(cache_key)
        if cache_deal_info:
            return json.loads(cache_deal_info)

    deal_info = get_deal_from_deal_zoho(record_id)
    if not deal_info:
        return None
    ttl = 300
    s3.set_cache_string(cache_key, json.dumps(deal_info), ttl)
    return deal_info

@fake_zoho
def get_deal_from_deal_zoho(record_id):
    try:
        crm_client = crm_client_handler()
        response = crm_client.DEALS.get_deal_by_deal_id(record_id=record_id)

        if response.status_code == 401:
            crm_client = crm_client_handler(refresh=True)
            response = crm_client.DEALS.get_deal_by_deal_id(record_id=record_id)
            deal_info = json.loads(response.text)['data'][0]

        elif response.status_code == 200:
            deal_info = json.loads(response.text)['data'][0]
        else:
            logger.warning(f"Get an error when get deal, record {record_id} {response.status_code} {response.text}")
            raise ValueError(f"Get an error when get deal, record {record_id}")
    except Exception:
        deal_info = {}
    return deal_info


def get_lead_from_deal_zoho(record_id='', deal_info={}):
    if not deal_info:
        deal_info = get_deal_from_deal_zoho(record_id)
    return deal_info.get('crm_lead_id')

# @pf.run_async_in_thread
def search_ichannels_lead(date_start = None, date_end = None):
    if date_start and date_end:
        try:
            crm_client = crm_client_handler()
            response = crm_client.LEADS.search_lead(criteria=f'((Created_Time_C3:greater_than:{date_start})and(Created_Time_C3:less_equal:{date_end})and(Lead_Source:equals:TW_AFF_ICHANNELS))')
            return response.text
        except:
            return {}

# @pf.run_async_in_thread
def search_ichannels_deal(date_start = None, date_end = None):
    if date_start and date_end:
        try:
            crm_client = crm_client_handler()
            response = crm_client.DEALS.search_deal(criteria=f'((Created_Time_C3:greater_than:{date_start})and(Created_Time_C3:less_equal:{date_end})and(Lead_Source:equals:TW_AFF_ICHANNELS))')
            return response.text
        except:
            return {}

@fake_zoho
def get_info_from_contact_zoho(contact_id):
    try:
        crm_client = crm_client_handler()
        response = crm_client.CONTACTS.get_contact_by_contact_id(contact_id)

        if response.status_code == 401:
            crm_client = crm_client_handler(refresh=True)
            response = crm_client.CONTACTS.get_contact_by_contact_id(contact_id)
            info = json.loads(response.text)['data'][0]

        elif response.status_code == 200:
            info = json.loads(response.text)['data'][0]

        else:
            raise ValueError(f"Get an error when get contact, record {contact_id} cause {response.text}")

    except Exception as e:
        logger.exception(f'get_info_from_contact_zoho({contact_id})')
        info = False
    return info


def package_sold_to_membership(package_sold, allow_multiple_package=True) -> str:
    membership = 'lifetime_membership'
    _package_solds = break_quantity_package_sold(package_sold)
    if len(_package_solds) == 0:
        return membership
    memberships = {}
    for package_sold in _package_solds:
        membership = zoho_helpers.QUANTITY_PACKAGES_NAME.get(package_sold.lower())

        memberships[membership] = _package_solds[package_sold]
    if allow_multiple_package and sum(memberships.values()) > 1:
        membership = ' and '.join(
            [f'{memberships[name]} x {name}' for name in memberships if memberships[name]])

    return membership


@fake_zoho
def get_data_from_deal_v0(crm_id):
    deal_info = get_deal_from_deal_zoho(crm_id)
    customer_info = get_info_from_contact_zoho(deal_info['Contact_Name']['id'])
    membership = get_membership(deal_info)
    email = customer_info.get('Email')
    name = customer_info['Full_Name']
    phone = customer_info['Phone']
    return name, email, phone, membership, crm_id, deal_info['Stage']


def get_membership_info(crm_info: dict):
    """
    LEAD: Field `Package` is mandatory
    DEAL: Field `Package_sold` is mandatory
    """
    membership = crm_info.get('package_payment') or crm_info.get('quantity_package') or \
                 crm_info.get('Package') or package_sold_to_membership(crm_info.get('Package_sold', crm_info.get('Package_Name', ''))) or \
                 None
    return membership

def get_membership_from_subform(data_crm: dict):
    if data_crm.get("Order_Information"):
        subform_data: list = data_crm.get("Order_Information") #Leads module
    elif data_crm.get("Order_info_by_products"):
        subform_data: list = data_crm.get("Order_info_by_products") # Deals module
    else:
        return None
    package_data = s3.get_subform_packages()
    if package_data is None:
        return None

    if len(subform_data) == 1:
        package_subform = subform_data[0]["Package_Name"]
        if subform_data[0]["Quantity"] == 1:
            return list(package_data.keys())[list(package_data.values()).index(package_subform)]
        return f'{subform_data[0]["Quantity"]} x {list(package_data.keys())[list(package_data.values()).index(package_subform)]}'
    else:
        result = ""
        for i, item in enumerate(subform_data):
            quantity = item["Quantity"]
            product_id = list(package_data.keys())[list(package_data.values()).index(item["Package_Name"])]
            result += f"{quantity} x {product_id}"
            if i < len(subform_data) - 1:
                result += " and "
        return result


def get_membership(crm_info: dict):
    """
    LEAD: Field `Package` is mandatory
    DEAL: Field `Package_sold` is mandatory
    """
    membership_subform = get_membership_from_subform(crm_info)
    if membership_subform is not None:
        return membership_subform

    membership = crm_info.get('package_payment') or crm_info.get('quantity_package') or \
                 crm_info.get('Package') or package_sold_to_membership(crm_info.get('Package_sold', crm_info.get('Package_Name', ''))) or \
                 'lifetime_membership'
    return membership

    # membership = crm_info.get('quantity_package')
    # if not membership:
    #     membership = crm_info.get('Package')
    #     if not membership or membership.lower() == 'quantity_package':
    #         membership = package_sold_to_membership(crm_info.get('Package_sold'))



def extract_deal_info_for_sms(crm_id, deal_info):
    if deal_info:
        email = deal_info.get('Email')
        if not email:
            customer_info = get_info_from_contact_zoho(deal_info['Contact_Name']['id'])
            email = customer_info.get('Email')
        name = deal_info['Deal_Name']
        phone = deal_info['Phone_number']
        stage = deal_info['Stage']
        membership = get_membership(deal_info)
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
        discount_code = deal_info.get('Discount_Code_Selling_Price', 'TELVI')
        return lead_source, amount, currency, voucher_list, lead_id, discount_code
    return None


@fake_zoho
def get_data_from_deal(crm_id):
    deal_info = get_deal_from_deal_zoho(crm_id)
    return extract_deal_info_for_sms(crm_id, deal_info)


@fake_zoho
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
        lead_source = deal_info['Lead_Source'] or ''
        # membership = get_membership(deal_info)
        # Should use package sold for COD since quantity_package field may not be update
        membership = get_membership(deal_info)
        # membership = package_sold_to_membership(deal_info.get('Package_sold'))
        discount_code = deal_info.get('Discount_Code_Selling_Price')
        return code, amount, name, email, phone, membership, crm_id, stage, discount_code, lead_source

    return None


def crm_update_record(record_id, data, module="LEAD"):
    try:
        if module == "LEAD":
            s3.del_cache_key(f"{settings.CRM_LEAD_CACHE_KEY_PREFIX}_{record_id}")
            response = crm_client_handler().LEADS.update_lead_info(record_id=record_id, data=data)
            if response.status_code == 401:
                response = crm_client_handler(refresh=True).LEADS.update_lead_info(record_id=record_id, data=data)

        elif module == "DEAL":
            s3.del_cache_key(f"{settings.CRM_DEAL_CACHE_KEY_PREFIX}_{record_id}")
            response = crm_client_handler().DEALS.update_deal_info(record_id=record_id, data=data)
            if response.status_code == 401:
                response = crm_client_handler(refresh=True).DEALS.update_deal_info(record_id=record_id, data=data)
        else:
            raise ValueError('UNIMPLEMENTED')
        logger.info(f'crm_update_record {record_id}, {data}: {response.text}')

        return response

    except Exception as e:
        logger.exception(f'Update {module}/record_id {record_id}, {data}: cause {e}')
        return None


@fake_zoho
def update_crm_field(record_id, field, value, _type="LEAD"):
    data = {"data": [{field: value}],
            "wf_trigger": "true"}

    return crm_update_record(record_id=record_id, data=data, module=_type)


# @fake_zoho
def update_crm_fields(record_id, field_value, _type="LEAD", all_data={}):
    quantity_package = field_value.get('quantity_package', '')
    amount_dict = field_value.get('amount_dict', {})
    quantity_check = is_quantity(quantity_package)
    quantity_dict = break_quantity_memberships(quantity_package)

    QUANTITY_PACKAGE = {}
    SUBFORM_DATA = {}
    subform_api_name = "Order_Information"

    if _type == "DEAL":
        subform_api_name = "Order_info_by_products"

    SUBFORM_DATA[subform_api_name] = []

    # Caused version 6, we need to clear subform data before update if not it will be appended more rows
    crm_update_record(record_id=record_id, data={"data": [{**SUBFORM_DATA}]}, module=_type)

    if quantity_check and amount_dict:
        QUANTITY_PACKAGE = parse_quantity_package(quantity_package, amount_dict)

    QUANTITY_PACKAGE["total_e3"] = sum(break_quantity_memberships(quantity_package).values())
    package_data = s3.get_subform_packages()
    if not package_data:
        raise ValueError("No package data from json!")

    for package_name, amount in amount_dict.items():
        quantity = quantity_dict.get(package_name, 1)
        _amount = amount / quantity
        pre_data = {
            "Created_By": "ELSA VIETNAM",
            "Package_Name": package_data.get(package_name),
            "Price": round(_amount, 2),
            "Quantity": quantity,
            "Total_Amount": amount
        }
        SUBFORM_DATA[subform_api_name].append(pre_data)

    data = {
        "data": [{**field_value, **QUANTITY_PACKAGE, **SUBFORM_DATA}],
        "wf_trigger": "true"
    }

    return crm_update_record(record_id=record_id, data=data, module=_type)


@fake_zoho
def update_crm_field_lead(record_id, field, value):
    return update_crm_field(record_id, field, value, _type="LEAD")


@fake_zoho
def update_crm_field_deal(record_id, field, value):
    return update_crm_field(record_id, field, value, _type="DEAL")


@fake_zoho
def update_shipment_status(record_id, delivery_status, reason='', delivery_partners=''):
    data = {
        "data": [
            {
                "Delivery_Status": delivery_status,
                "Delivery_Partners": delivery_partners,
                "Reason_1": reason,
            }
        ],
        "wf_trigger": "true"
    }
    try:

        response = crm_update_record(record_id=record_id, data=data, module="DEAL")
        logger.info(f'update_shipment_status {record_id}, delivery_status {delivery_status}, delivery_partners {delivery_partners} successful. {response.text}')
        return response.text

    except Exception as e:
        logger.exception(f'update_shipment_status {record_id}, delivery_status {delivery_status} cause {e}')
        return None


@fake_zoho
def get_lead_owner(record_id):
    try:
        response = get_lead_by_lead_id(lead_id=record_id)
        lead_owner_id = json.loads(response)['data'][0]['Owner']['id']
    except Exception:
        lead_owner_id = "3360854000000161021"  # default Owner ELSA PM

    return lead_owner_id


@fake_zoho
def update_lead_payment_method(record_id, payment_method):
    return update_crm_field(record_id, 'Payment_method', payment_method, _type="LEAD")


@fake_zoho
def convert_lead_to_deal(record_id, payment_method, amount, deal_name, voucher_list, **kwargs):
    crm_client = crm_client_handler(refresh=True)
    phone = kwargs.get("phone")
    email = kwargs.get("email")

    if not record_id or str(record_id) == 'undefined':
        try:
            search_res = crm_client.LEADS.search_lead(criteria=f'((Email:equals:{email})and(Phone:equals:{phone}))')
            record_id = json.loads(search_res.text)['data'][0]['id']
            print(f"crm_id found: {record_id}")
        except:
            logger.error(f"Could not found CRMID of lead: {email} {phone}")
            return None

    try:
        """
        Close Won a lead
        """
        voucher_code = ', '.join(voucher_list)
        code = voucher_code
        membership_str = ""
        subform_data = []
        update_subform_data = False

        if len(voucher_code) > 125:
            code = f"{voucher_code[:125]}..."
        _data = {
            "Payment_method": payment_method,
            "Deal_Name": deal_name,
            "Phone_number": phone,
            # "Email": email,
            "Amount": int(amount),
            "Code": str(code),
            "voucher_code": str(voucher_code),
            "Pipeline": "Standard (Standard)",
        }
        if 'price_reducing_code' in kwargs:
            _data['Discount_Code'] = kwargs['price_reducing_code']

        if 'package_dict' in kwargs:
            try:
                package_dict = kwargs.get('package_dict')
                total_amount = sum(x.get('amount', 0) for x in package_dict.values())
                package_data = s3.get_subform_packages()
                if not package_data:
                    package_data = {}
                """
                package_dict = {
                    'one_year_credit': {
                        'quantity': 1,
                        'price': 1800,
                        'amount': 1800,
                        'currency': 'thb',
                        'vouchers': ['THTELMRRWKNRXG42A'],
                        'product_type': 'ELSA_SPEAK',
                        'usd': 54.58,
                        'usd_ratio': 32.976498
                    },
                    ...
                }
                """
                if len(package_dict) > 0 and int(total_amount) != int(amount):
                    update_subform_data = True
                    _mem = []
                    if len(package_dict) == 1:
                        mem = next(iter(package_dict))
                        quantity = package_dict.get(mem, {}).get('quantity', 1)
                        subform_data.append({
                            "Created_By": "ELSA VIETNAM",
                            "Package_Name": package_data.get(mem, mem),
                            "Price": int(amount)/int(quantity),
                            "Quantity": int(quantity),
                            "Total_Amount": int(amount)
                        })
                        if quantity > 1:
                            _mem.append(f"{quantity} x {mem}")
                        else:
                            _mem.append(f"{mem}")
                    else:
                        for _package in package_dict.keys():
                            _mem.append(f"{package_dict[_package].get('quantity')} x {_package}")
                        for package_name, package_detail in package_dict.items():
                            _price = float(package_detail.get('price'))
                            _amount = float(package_detail.get('amount'))
                            exchange_rate = float(kwargs.get('exchange_rate', 1))
                            pre_data = {
                                "Created_By": "ELSA VIETNAM",
                                "Package_Name": package_data.get(package_name, package_name),
                                "Price": round(_price * exchange_rate, 2),
                                "Quantity": package_detail.get('quantity', 1),
                                "Total_Amount": round(_amount * exchange_rate, 2)
                            }
                            subform_data.append(pre_data)
                    membership_str = ' and '.join(_mem)
            except Exception as e:
                logger.exception(e)
                pass


        data = {
            "data": [
                {
                    "overwrite": True,
                    "notify_lead_owner": True,
                    "Deals": _data
                }
            ]
        }

        if update_subform_data and len(subform_data) > 0:
            crm_update_record(record_id=record_id, data={"data": [{"Order_Information": [], "Submit_Deal": True, "Payment_method": payment_method}]}, module="LEAD")

        time.sleep(1)
        # first attempt
        response = crm_client.LEADS.convert_lead(record_id=record_id, data=data)
        logger.info(f"zoho convert_lead_to_deal for {record_id}, response code: {response.status_code} response info: {response.text}. Subform data: {subform_data}")

        def _parse_response_and_update(resp):
            try:
                if resp is None:
                    return False
                if resp.status_code == 200:
                    resp_json = json.loads(resp.text)
                    deal_id = resp_json['data'][0]['details']['Deals']['id']
                    update_deal_on_zoho(deal_id, voucher_list, subform_data=subform_data if update_subform_data else [], **kwargs)
                    return True
                return False
            except Exception:
                logger.exception(f"Could not parse convert_lead response for {record_id}. Response: {getattr(resp, 'text', None)}")
                return False

        if _parse_response_and_update(response):
            logger.info(f"lead record {record_id} is converted. Status: {response.status_code}")
        else:
            need_refresh = False
            try:
                if getattr(response, 'status_code', None) == 401:
                    need_refresh = True
                else:
                    resp_json = json.loads(response.text) if response and getattr(response, 'text', '') else {}
                    if isinstance(resp_json, dict) and resp_json.get('code') == 'INVALID_TOKEN':
                        need_refresh = True
            except Exception:
                pass

            if need_refresh:
                logger.warning(f"convert_lead_to_deal::: {record_id} Invalid token or unauthorised - refreshing token and retrying...")
                try:
                    # refresh token and retry
                    crm_client = crm_client_handler(refresh=True)
                    time.sleep(0.2)  # short backoff
                    response = crm_client.LEADS.convert_lead(record_id=record_id, data=data)
                    logger.info(f"zoho convert_lead_to_deal RETRY for {record_id}, response code: {getattr(response, 'status_code', 'N/A')} response info: {getattr(response, 'text', '')}")
                    if _parse_response_and_update(response):
                        logger.info(f"lead record {record_id} is converted after token refresh. Status: {response.status_code}")
                    else:
                        try:
                            logger.warning(f"convert_lead_to_deal::: {record_id} retry failed - trying full access token refresh")
                            TokenHandler().refresh_access_token()
                            crm_client = crm_client_handler(refresh=True)
                            time.sleep(0.2)
                            response = crm_client.LEADS.convert_lead(record_id=record_id, data=data)
                            logger.info(f"zoho convert_lead_to_deal FULLREFRESH RETRY for {record_id}, response: {getattr(response, 'status_code', 'N/A')} response info: {getattr(response, 'text', '')}")
                            if _parse_response_and_update(response):
                                logger.info(f"lead record {record_id} is converted after full token refresh. Status: {response.status_code}")
                        except Exception:
                            logger.exception(f"Failed to retry convert_lead_to_deal with full token refresh for {record_id}")
                            logger.error(f"Could not convert/update deal cause deal_id invalid {record_id}. Response: {getattr(response, 'text', None)}")
                except Exception:
                    logger.exception(f"convert_lead_to_deal: attempted to refresh token for {record_id} and retry, but failed.")

            if _parse_response_and_update(response):
                logger.info(f"lead record {record_id} is converted after refresh attempts. Status: {getattr(response, 'status_code', 'N/A')}")
            elif getattr(response, 'status_code', None) == 200:
                try:
                    deal_id = json.loads(response.text)['data'][0]['details']['Deals']['id']
                    update_deal_on_zoho(deal_id, voucher_list, subform_data=subform_data if update_subform_data else [], **kwargs)
                    logger.info(f"lead record {record_id} is converted. Status: 200")
                except Exception:
                    logger.exception(f"Failed to parse convert_lead response for {record_id} even though server returned 200. Response text: {getattr(response, 'text', '')}")
            elif getattr(response, 'status_code', None) == 400:
                logger.warning(f"convert lead {record_id} error. Debug code key error {json.loads(response.text)}. Payload data: {data}")
                try:
                    err_json = json.loads(response.text)
                    if err_json.get('code') == 'INVALID_DATA':
                        logger.warning(f'convert_lead_to_deal INVALID_DATA::: {record_id} - {err_json}')
                    elif err_json.get('code') == 'ID_ALREADY_CONVERTED':
                        logger.warning(f"{record_id} already converted. Create a new deal using copy leads")
                        try:
                            searching = search_deal_by_lead_id(lead_id=record_id)
                            data = json.loads(searching)['data'][0]
                            logger.info(f"Found record {record_id} on Converted Lead. Trying create a new Deal.....")
                            data_tracking_map: dict = zoho_helpers.deal_tracking_mapper(data)
                            if membership_str:
                                data_tracking_map['Package'] = membership_str
                                data_tracking_map['Package_Name'] = membership_str
                            deal_data = {
                                "data": [
                                    {
                                        "Deal_Name": f"{deal_name} (Clone)",
                                        "Payment_method": payment_method,
                                        "Amount": int(amount),
                                        "Code": str(code),
                                        "crm_lead_id": record_id,
                                        "Stage": "Proposal",
                                        "Pipeline": "Standard (Standard)",
                                        **data_tracking_map
                                    }]}

                            deal_response = crm_client.DEALS.create_deal(data=deal_data)
                            if getattr(deal_response, 'status_code', None) == 201:
                                deal_id = json.loads(deal_response.text)['data'][0]["details"]["id"]
                                logger.info(f"Created new deal {deal_id} successfully, deal data: {deal_data}")
                                update_deal_on_zoho(deal_id, voucher_list, subform_data=subform_data, **kwargs)
                            else:
                                logger.error(f"Convert_lead_to_deal::: {record_id} Get an error when create new deal {getattr(deal_response, 'text', '')}")

                        except Exception as e:
                            raise e
                except Exception:
                    logger.exception('Failed to parse error details')
            else:
                logger.error(f"Convert_lead_to_deal failed::: {record_id} - {getattr(response, 'status_code', 'N/A')} {getattr(response, 'text', '')}")
                try:
                    from api.models import ZohoFailedConversion
                    args_dumped = json.dumps([record_id, payment_method, amount, deal_name, voucher_list])
                    kwarg_dumped = json.dumps(kwargs)
                    reason = getattr(response, 'text', '')[:255]
                    row = ZohoFailedConversion.new(function='convert_lead_to_deal', args_dumped=args_dumped, kwarg_dumped=kwarg_dumped, reason=reason)
                    logger.info(f"Saved ZohoFailedConversion id {row.id} for convert_lead_to_deal {record_id}")
                except Exception:
                    logger.exception(f"Failed to persist convert_lead_to_deal failure for {record_id}")
    except Exception as e:
        logger.exception(f'convert_lead_to_deal lead_id {record_id}, deal_name {deal_name} cause {e}')


@fake_zoho
def update_lead_address(record_id, street, date, city='', district='', ward=''):
    data = {
        "data": [{
            "Street": street,
            "Description": date,
            "City_new": city,
            "District": district,
            "Ward": ward,
        }],
        "wf_trigger": "true"
    }

    try:
        response = crm_update_record(record_id=record_id, data=data, module="LEAD")
        logger.info(f"Updated for {record_id} with {response.text}")
    except Exception as e:
        logger.exception(f"Failed saving lead (id {record_id}) cause {e}")


@fake_zoho
def update_deal_on_zoho(record_id, voucher_list, method='online', **kwargs):
    """
    Close Won a deal
    """
    closing_date = pendulum.now().to_date_string()
    voucher_code = ', '.join(voucher_list)
    code = voucher_code
    if len(voucher_code) > 125:
        code = f"{voucher_code[:125]}..."
    data = {
        "data": [
            {
                "Closing_Date": closing_date,
                "Stage": 'Closed Won',
                "Code": str(code),
                "voucher_code": str(voucher_code),
                "Submit_Order_Information": True,
            }
        ]
    }
    if "country_amount" in kwargs:
        data["data"][0]["Country_Amount"] = kwargs["country_amount"]
    if "invoice_id" in kwargs:
        data["data"][0]["Invoice_ID"] = kwargs["invoice_id"]
    if "currency" in kwargs:
        data["data"][0]["Deal_Currency"] = kwargs["currency"].upper()
    if "exchange_rate" in kwargs:
        data["data"][0]["Deal_Exchange_Rate"] = kwargs["exchange_rate"]
    if "subform_data" in kwargs:
        subform_data = kwargs.get("subform_data", [])
        if len(subform_data) > 0:
            data["data"][0]["Order_info_by_products"] = subform_data

    if method == 'cod':
        # Deal COD only closed manually since
        data = {
            "data": [
                {
                    "Code": str(code),
                    "voucher_code": str(voucher_code),
                }
            ]
        }

    try:
        response = crm_update_record(record_id=record_id, data=data, module="DEAL")
        logger.warning(f"Updated for {record_id} with {response.text}")

    except Exception as e:
        logger.exception(f'update_deal_on_zoho deal_id {record_id} voucher_list {voucher_list} cause {e}')


@fake_zoho
def update_payment_deal_on_zoho(record_id, voucher_list, method, amount=None, country_amount=0.00, invoice_id='', currency='VND', exchange_rate=1.0):
    """
        Close Won a deal
        """
    closing_date = pendulum.now().to_date_string()
    code = ', '.join(voucher_list)
    if len(code) > 125:
        code = f"{code[:125]}..."
    data = {
        "data": [
            {
                "Closing_Date": closing_date,
                "Stage": 'Closed Won',
                "Code": str(code),
                "Payment_method": method,
                "Country_Amount": round(float(country_amount), 2),
                "Invoice_ID": invoice_id,
                "Deal_Currency": currency.upper(),
                "Deal_Exchange_Rate": exchange_rate,
            }
        ]
    }

    if amount:
        data["data"][0]["Amount"] = int(amount)

    try:
        response = crm_update_record(record_id=record_id, data=data, module="DEAL")
        logger.warning(f"Updated for {record_id} with {response.text}")
    except Exception as e:
        logger.exception(f'update_payment_deal_on_zoho deal_id {record_id} voucher_list {voucher_list} cause {e}')


@fake_zoho
def get_contact_id_from_deal_zoho(record_id):
    try:
        crm_client = crm_client_handler()
        response = crm_client.DEALS.get_deal_by_deal_id(record_id=record_id,
                                                        fields=['Contact_Name'])
        if response.status_code == 200:
            contact_id = json.loads(response.text)['data'][0]['Contact_Name']['id']

        elif response.status_code == 401:
            crm_client = crm_client_handler(refresh=True)
            response = crm_client.DEALS.get_deal_by_deal_id(record_id=record_id,
                                                            fields=['Contact_Name'])
            contact_id = json.loads(response.text)['data'][0]['Contact_Name']['id']
        else:
            raise ValueError(f"get_contact_id_from_deal_zoho Get an error, record {record_id}")

    except Exception as e:
        logger.exception(f'get_contact_id_from_deal_zoho deal_id {record_id} cause {e}')
        contact_id = False
    return contact_id


def search_failed_deal(phone, deal_id):

    try:
        crm_client = crm_client_handler()
        fields = ['Deal_Name', 'Phone_number', 'Email', 'Package_sold', 'Stage', 'Payment_method', 'Owner']
        response = crm_client.DEALS.search_deal(phone=phone, fields=fields)
        if response.status_code == 200:
            response_json = json.loads(response.text)
            if response_json['info']['count'] > 1:
                closed_lost_count = 0
                deal_name = ''
                deal_owner_email = ''
                deal_phone = ''
                for i in response_json['data']:
                    if i['Stage'] in ['Duplicated', 'Closed Lost']:
                        closed_lost_count += 1

                    if i['id'] == deal_id:
                        deal_name = i['Deal_Name']
                        deal_name = deal_name + ' [BLACKLIST]'
                        deal_owner_email = i['Owner']['email']

                if closed_lost_count >= 2:
                    update_crm_field(record_id=deal_id, field='Deal_Name', value=deal_name, _type="DEAL")
                    subject_email, from_email = f'[CRM] - DEAL ID {deal_id} IN BLACKLIST', settings.EMAIL_HOST_USER
                    content_email = f'The Deal ID {deal_id} created has phone number in the blacklist. ' \
                                    f'Because {phone} canceled too many COD deals.' \
                                    f'https://crm.zoho.com/crm/org670830725/tab/Potentials/{deal_id}'
                    to_emails = ('logistics@elsanow.io', deal_owner_email)
                    pf.send_email_async(subject_email, content_email, from_email, to_emails)
                    # Save records to spreadsheet
                    deal_phone = response_json['data'][0]['Phone_number']
                    deal_email = response_json['data'][0]['Email']
                    package_sold = response_json['data'][0]['Package_sold']
                    deal_owner_name = response_json['data'][0]['Owner']['name']
                    zoho_helpers.write_blacklist_deal_to_spreadsheet(deal_id, deal_name, deal_phone, deal_email, package_sold,
                                                                     deal_owner_name, closed_lost_count)
        else:
            logger.error(f"search_failed_deal::: Get an error when search Deal, record {deal_id}, response {response}")

    except Exception as ex:
        logger.error(ex)
        raise ex


def get_deal_by_deal_id(deal_id, fields=()):

    try:
        crm_client = crm_client_handler()
        response = crm_client.DEALS.get_deal_by_deal_id(record_id=deal_id, fields=fields)

        if response.status_code == 401:
            crm_client = crm_client_handler(refresh=True)
            response = crm_client.DEALS.get_deal_by_deal_id(record_id=deal_id, fields=fields)
            return response.text

        elif response.status_code == 200:
            return response.text

        else:
            raise ValueError(f"Get an error when search Deal, record {deal_id}")

    except Exception as ex:
        logger.error(ex)
        raise ex


def clone_deal_from_deal(in_deal_id):

    try:
        crm_client = crm_client_handler()

        fields = ("Deal_Name", "Phone_number", "Email", "Package", "Package_sold", "Amount", "Payment_method", "Promotions",
                  "Owner", "Discount_Code", "Discount_Code_Selling_Price", "Lead_Source", "UTM_Source", "Source_List",
                  "UTM_Medium", "UTM_Campaign", "UTM_Content", "UTM_Term", "campaign_id", "adset_id", "ads_id",
                  "GCLID_Field", "FBCLID_Field", "crm_lead_id", "Pick_up_address_N_i_l_y_h_ng", "Ward_Ph_ng_X1",
                  "District_Qu_n_Huya_n", "City_Th_nh_Ph", "messenger_user_id", "G_Keyword", "G_Matchtype", "fbp",
                  "browser_id", "user_agent", "user_ip", "Contact_Name")
        response = get_deal_by_deal_id(deal_id=in_deal_id)
        json_response = json.loads(response)['data'][0]

        out_data = {}
        for i in fields:
            if i == 'Owner':
                out_data['Owner'] = json_response[i]['id']
            else:
                out_data[i] = json_response[i]

        deal_data = {"data": [{**out_data}]}

        # Create a new deal
        deal_response = crm_client.DEALS.create_deal(data=deal_data)
        if deal_response.status_code == 401:
            deal_response = crm_client_handler(True).DEALS.create_deal(data=deal_data)

        deal_id = json.loads(deal_response.text)['data'][0]['details']['id']
        logger.info(f"clone_deal_from_deal::: {in_deal_id} ==>> {deal_id}")

        return deal_id

    except Exception as ex:
        raise ex

def search_deal_by_email(email):
    try:
        crm_client = crm_client_handler()
        response = crm_client.DEALS.search_deal(email=email)
        if response.status_code == 401:
            crm_client = crm_client_handler(refresh=True)
            response = crm_client.DEALS.search_deal(email=email)
            return response.text

        elif response.status_code == 200:
            return response.text

        else:
            return response.text
    except Exception as ex:
        logger.error(ex)
        raise ex
