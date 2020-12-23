import json
import gspread
import os
import redis
# from elsawebsite.utils.redis import mem_cache
from oauth2client.service_account import ServiceAccountCredentials
from elsawebsite import settings
from elsawebsite.elsa_dw.facebook.ads.ads_info import FacebookAdsInfo

mem_cache = redis.Redis(host=os.getenv('REDIS_DB_HOST'),
                        port=6379,
                        db=1,
                        )


def query_dict_parser(query_dict):
    utm_source = query_dict.get("utm_source", "")
    utm_medium = query_dict.get("utm_medium", "")
    utm_campaign = query_dict.get("utm_campaign", "")
    utm_content = query_dict.get("utm_content", "")
    utm_term = query_dict.get("utm_term", "")
    campaign_id = query_dict.get("campaign_id", "")
    adset_id = query_dict.get("adset_id", "")
    ads_id = query_dict.get("ads_id", "")
    fbclid = query_dict.get("fbclid", "")
    gclid = query_dict.get("gclid", "")
    campaign_id = query_dict.get("campaignid", "")
    adgroup_id = query_dict.get("adgroupid", "")
    ad_id = query_dict.get("adid", "")
    keyword = query_dict.get(r"keyword", "")
    matchtype = query_dict.get(r"matchtype", "")
    gclid = query_dict.get("gclid", "")


def post_data_parser(post_data):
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
