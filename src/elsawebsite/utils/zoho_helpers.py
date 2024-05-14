import os
import re
from pathlib import PurePosixPath
import logging
import gspread
import socket
import pendulum
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from oauth2client.service_account import ServiceAccountCredentials
from tinydb import TinyDB, Query

from elsawebsite import settings
from elsawebsite.elsa_dw.facebook.ads.ads_info import FacebookAdsInfo
from elsawebsite.elsa_dw.zoho.commons.scheduler import sched
from elsawebsite.utils import email
from elsawebsite.utils.jsonb64encode import GET_GG_SERVICE_ACCOUNT_JSON

logger = logging.getLogger(__name__)
server_env = "DEV" if settings.ENVIRON == "DEV" or os.getenv("IS_GITLAB_CI") else "PROD"
# tiny_db_blacklist = TinyDB(
#             PurePosixPath(settings.MAIN_DIR + "/elsa_dw/misc").joinpath("email_blacklist.json"),
#             sort_keys=False, indent=4, separators=(',', ': ')).table("zoho_crm_email_blacklist")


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
        "Discount_Code_Selling_Price": lead_dict_data.get("Discount_Code_Selling_Price"),
        "Lead_Source": lead_dict_data.get("Lead_Source"),
        "UTM_Source": lead_dict_data.get("UTM_Source"),
        "Source_List": lead_dict_data.get("Source_List"),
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
        "messenger_user_id": lead_dict_data.get("messenger_user_id"),
        "G_Keyword": lead_dict_data.get("G_Keyword"),
        "G_Matchtype": lead_dict_data.get("G_Matchtype"),
        "fbp": lead_dict_data.get("fbp"),
        "ga": lead_dict_data.get("ga"),
        "gid": lead_dict_data.get("gid"),
        "browser_id": lead_dict_data.get("browser_id"),
        "user_agent": lead_dict_data.get("user_agent"),
        "user_ip": lead_dict_data.get("user_agent"),

    }

    return deal_out_put

def contact_tracking_mapper(lead_dict_data, kwargs):
    if not isinstance(lead_dict_data, dict):
        raise ValueError('lead_dict_data must be dict')

    deal_out_put = {
        # TODO: Check deal out put key
        "Phone_number": lead_dict_data.get("Phone"),
        "Email": lead_dict_data.get("Email"),
        "Package": lead_dict_data.get("Package1"),
        "Package_sold": lead_dict_data.get("Package1"),
        "Promotions": lead_dict_data.get("Promotions"),
        "Discount_Code": lead_dict_data.get("Discount_Code"),
        "Discount_Code_Selling_Price": kwargs.get("price_reducing_code", ""),
        "Lead_Source": lead_dict_data.get("Lead_Source"),
        "UTM_Source": lead_dict_data.get("UTM_Source"),
        "UTM_Medium_1": lead_dict_data.get("UTM_Medium"),
        "UTM_Campaign": lead_dict_data.get("UTM_Campaign"),
        "UTM_Content": lead_dict_data.get("UTM_Content"),
        "UTM_Term": lead_dict_data.get("UTM_Term"),
        "campaign_id": lead_dict_data.get("campaign_id"),
        "adset_id": lead_dict_data.get("adset_id"),
        "ads_id": lead_dict_data.get("ads_id"),
        "GCLID_Field": lead_dict_data.get("GCLID_Field"),
        "FBCLID_Field": lead_dict_data.get("FBCLID_Field"),
        "crm_lead_id": lead_dict_data.get("crm_lead_id"),
        "Ward_Ph_ng_X1": lead_dict_data.get("Ward_Ph_ng_X"),
        "District_Qu_n_Huya_n": lead_dict_data.get("District_Qu_n_Huy_n"),
        "City_Th_nh_Ph": lead_dict_data.get("City_Th_nh_Ph"),
        "messenger_user_id": lead_dict_data.get("messenger_user_id"),
        "G_Keyword": lead_dict_data.get("G_Keyword"),
        "G_Matchtype": lead_dict_data.get("G_Matchtype")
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
    # creds = ServiceAccountCredentials.from_json_keyfile_name(
    #     os.path.join(settings.MAIN_DIR, 'client_secret.json'), scope)
    creds = ServiceAccountCredentials.from_json_keyfile_dict(GET_GG_SERVICE_ACCOUNT_JSON, scopes=scope)
    return gspread.authorize(creds)


def fetch_data_from_spreadsheet(work_sheet_name):
    client = create_gspread_client().open_by_key(key="1m0e8c2xAjPPAKp_vCp7wiv5h0AplzvnR_qT3P2KMTbg")
    worksheet = client.worksheet(work_sheet_name)
    data = worksheet.get_all_records()
    return data


# @sched.scheduled_job(trigger='cron', day_of_week='mon-fri', hour=0)
def save_maillist_to_db():
    return  # Temporarily disable this job
    tiny_db_blacklist = TinyDB(
        PurePosixPath(settings.MAIN_DIR + "/elsa_dw/misc").joinpath("email_blacklist.json"),
        sort_keys=False, indent=4, separators=(',', ': ')).table("zoho_crm_email_blacklist")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(("127.0.0.1", 47201))
        if server_env == "PROD":
            logging.info("Scheduler.save_maillist_to_db is running @daily from Mon to Fri")
            query = Query()
            for i in fetch_data_from_spreadsheet("crm_email_blacklist"):
                if not tiny_db_blacklist.search(query.email == i['email'].lower()):
                    _ = {'email': i['email'].lower()}
                    tiny_db_blacklist.insert(_)
            logger.info(f"We have {len(tiny_db_blacklist)} blocked emails")
        else:
            logger.warning(f"Scheduler.save_maillist_to_db stopped. Because only run on PROD, current is {server_env}")
    except socket.error:
        logging.info(f"Scheduler.zoho_token_updater already started, PID {os.getpid()} DO NOTHING")
    except Exception as e:
        email.send_mail_async(['tomia@elsanow.io'], 'save_maillist_to_db', f'{e}')
        logging.exception(f'save_maillist_to_db:: {e}')
        pass


def is_disposable(e):
    # tiny_db_blacklist = TinyDB(
    #     PurePosixPath(settings.MAIN_DIR + "/elsa_dw/misc").joinpath("email_blacklist.json"),
    #     sort_keys=False, indent=4, separators=(',', ': ')).table("zoho_crm_email_blacklist")
    # query = Query()
    # if tiny_db_blacklist.search(query.email == e.lower()):
    #     return True

    return False


def write_blacklist_deal_to_spreadsheet(deal_id, deal_name, deal_phone, deal_email, package_sold,
                                        deal_owner, closed_lost_count):
    deal_link = f'https://crm.zoho.com/crm/org670830725/tab/Potentials/{deal_id}'
    client = create_gspread_client().open_by_key(key="1TAxPFm6GonW1sOxGaO40dVcEfXnn8IpOzkydJFrNzCw")
    updated_time = pendulum.now(tz='Asia/Ho_Chi_Minh').to_datetime_string()
    ws = client.worksheet("deal_list")
    row = [deal_id, deal_name, deal_phone, deal_email, package_sold,
           deal_owner, deal_link, closed_lost_count, updated_time]
    ws.append_row(values=row)


QUANTITY_PACKAGES_NAME = {
    'book 1 - oxford starter': 'oxford_starter',
    'book 2 - oxford elementary': 'oxford_elementary',
    'book 3 - oxford pre-intermediate': 'oxford_pre_intermediate',
    'book 4 - oxford intermediate': 'oxford_intermediate',
    'book 5 - oxford upper-intermediate': 'oxford_upper_intermediate',
    'book 6 - oxford advanced': 'oxford_advanced',
    'khóa học nói tiếng anh elsa 1 năm': 'one_year_credit',
    'khóa học nói tiếng anh elsa 1 tháng': 'one_month_credit',
    'khóa học nói tiếng anh elsa 2 năm': 'two_years_credit',
    'khóa học nói tiếng anh elsa 3 tháng': 'three_months_credit',
    'khóa học nói tiếng anh elsa 6 tháng': 'six_months_credit',
    'khóa học nói tiếng anh elsa không giới hạn': 'lifetime_membership',
    'oxford all books': 'oxford_all_books',
    'lifetime_membership': 'lifetime_membership',
    'one_month_credit': 'one_month_credit',
    'one_year_credit': 'one_year_credit',
    'oxford_advanced': 'oxford_advanced',
    'oxford_elementary': 'oxford_elementary',
    'oxford_intermediate': 'oxford_intermediate',
    'oxford_pre_intermediate': 'oxford_pre_intermediate',
    'oxford_starter': 'oxford_starter',
    'oxford_upper_intermediate': 'oxford_upper_intermediate',
    'six_months_credit': 'six_months_credit',
    'three_months_credit': 'three_months_credit',
    'two_years_credit': 'two_years_credit',
}


