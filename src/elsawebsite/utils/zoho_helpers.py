import gspread
import os
import redis
import re
# from elsawebsite.utils.redis import mem_cache
from oauth2client.service_account import ServiceAccountCredentials
from elsawebsite import settings
from elsawebsite.elsa_dw.facebook.ads.ads_info import FacebookAdsInfo
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

mem_cache = redis.Redis(host=os.getenv('REDIS_DB_HOST'),
                        port=6379,
                        db=1,
                        )


def remove_email_vietnamese_accent(s):
    s = s.lower()
    s = re.sub('[áàảãạăắằẳẵặâấầẩẫậ]', 'a', s)
    s = re.sub('[éèẻẽẹêếềểễệ]', 'e', s)
    s = re.sub('[óòỏõọôốồổỗộơớờởỡợ]', 'o', s)
    s = re.sub('[íìỉĩị]', 'i', s)
    s = re.sub('[úùủũụưứừửữự]', 'u', s)
    s = re.sub('[ýỳỷỹỵ]', 'y', s)
    s = re.sub('đ', 'd', s)
    s = s.strip()
    s = s.replace(" ", "")
    return s


def email_validator(email_address):
    email_address = remove_email_vietnamese_accent(email_address)

    try:
        validate_email(email_address)
    except ValidationError:
        return "crm.admin@elsanow.io"
    return email_address.lower()


def check_phone(phone_number):
    re_phone = re.compile(r'^(?:\+?)?[0-9]\d{2,12}$')
    phone = ''.join([c for c in phone_number if c.isdigit()])
    if re_phone.match(phone) and len(phone) > 9:
        return phone
    else:
        return False


def get_fb_ad_info(ad_id):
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


def create_gspread_client():
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_name(
        os.path.join(settings.MAIN_DIR, 'client_secret.json'), scope)
    return gspread.authorize(creds)


def fetch_data_from_blacklist():
    client = create_gspread_client().open_by_key(key="1m0e8c2xAjPPAKp_vCp7wiv5h0AplzvnR_qT3P2KMTbg")
    worksheet = client.worksheet("crm_email_blacklist")
    return worksheet.col_values(1)


def push_email_blacklist_to_redis():
    current_list = fetch_data_from_blacklist()
    for email in current_list:
        try:
            mem_cache.hexists("crm_email_blacklist", str(email))
            print(f"update {email}")
        except Exception as e:
            raise e


def search_email_from_redis(email):
    try:
        return_email = mem_cache.hget(name="crm_email_blacklist", key=str(email))
        print(return_email)
        if return_email is not None:
            return return_email.decode('utf-8')
        else:
            return None
    except Exception as e:
        raise e
