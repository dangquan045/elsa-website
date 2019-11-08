import os
import requests
import json
import logging
import gspread
import datetime

from oauth2client.service_account import ServiceAccountCredentials

from django.template.loader import get_template
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.mail import send_mail
from .utilities_views import get_token


def send_email(name, to_email, voucher_list, discount_code, country):
    if (country == 'VN'):
        plaintext = get_template('emails/payment-new/voucher-vn.txt')
        htmly = get_template('emails/payment-new/voucher-vn.html')
    elif (country == 'JP'):
        plaintext = get_template('emails/payment-new/voucher-jp.txt')
        htmly = get_template('emails/payment-new/voucher-jp.html')
    else:
        plaintext = get_template('emails/payment-new/voucher-en.txt')
        htmly = get_template('emails/payment-new/voucher-en.html')

    d = {'name': name, 'voucher_list': voucher_list, 'discount_code': discount_code, 'customer_email': to_email}
    subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
    to_list = ['cs@elsanow.io', to_email]
    try:
        text_content = plaintext.render(d)
        html_content = htmly.render(d)
        msg = EmailMultiAlternatives(subject, text_content, from_email, to_list)
        msg.attach_alternative(html_content, "text/html")
        msg.send()
    except Exception as e:
        logging.debug("Send Email failed: ", e)
        print("Send Email failed: ", e)


def login_to_fpt():
    FPT_LOGIN_URL = settings.SMS_SERVICE_URL + '/api/v1/login'
    body = {"email": 'admin@gmail.com', "password": '123456'}
    try:
        response = requests.post(FPT_LOGIN_URL, json=body)
    except Exception as e:
        logging.exception(e)
    token = False
    try:
        if json.loads(response.text)['status'] == 'success':
            token = json.loads(response.text)['data']['token']
    except Exception as e:
        token = ''
        logging.exception(e)

    return token


def send_to_fpt(name, email, voucher_list, phone, membership, payment_method):
    token = login_to_fpt()
    if token:
        for voucher in voucher_list:
            FPT_API_URL = settings.SMS_SERVICE_URL + '/api/v1/orders/create-order'
            body = {"phone": phone, "payment_method": payment_method, "email": email, "name": name, "payment_status": 1,
                    "delivery_status_code": 0, "product_code": membership, "voucher_code": voucher}
            headers = {"Authorization": 'Bearer %s' % token}
            try:
                response = requests.post(FPT_API_URL, headers=headers, json=body)
            except Exception as e:
                logging.exception(e)


def send_to_fpt_cod(name, email, phone, membership, deal_id, stage):
    token = login_to_fpt()
    if token:
        FPT_API_URL = settings.SMS_SERVICE_URL + '/api/v1/orders/create-order'
        body = {"phone": phone, "payment_method": 'COD', "email": email, "name": name, "payment_status": 0,
                "delivery_status_code": 0, "product_code": membership, "deal_id": deal_id, "stage": stage}
        headers = {"Authorization": 'Bearer %s' % token}
        try:
            response = requests.post(FPT_API_URL, headers=headers, json=body)
        except Exception as e:
            logging.exception(e)


def update_cod_success(voucher_list, fpt_id):
    token = login_to_fpt()
    if token:
        FPT_API_URL = settings.SMS_SERVICE_URL + '/api/v1/orders/create-order'
        body = {"phone": phone, "payment_method": 'COD', "email": email, "name": name, "payment_status": 0,
                "delivery_status_code": 0, "product_code": membership, "deal_id": deal_id}
        headers = {"Authorization": 'Bearer %s' % token}
        try:
            response = requests.post(FPT_API_URL, headers=headers, json=body)
        except Exception as e:
                logging.exception(e)


def post_to_gsheet(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt, device,
                   phone, method):
    now = datetime.datetime.now()
    formatted_date = now.strftime("%Y-%m-%d")
    month = now.strftime("%m")
    DIRNAME = os.path.dirname(__file__)
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_name(os.path.join(DIRNAME, 'client_secret.json'), scope)
    client = gspread.authorize(creds)
    try:
        post_to_rev_tracking(client, membership, voucher_list, customer_email, formatted_date, discount_code, amt,
                             discount_percent, month, method, phone)
    except Exception as e:
        print("Post to g sheet Error: ", e)
        print(
        "post_to_rev_tracking failed: ", [membership, voucher_list, customer_email, formatted_date, discount_code])
        logging.debug("post_to_rev_tracking failed: ",
                      [membership, voucher_list, customer_email, formatted_date, discount_code])

    sheet = client.open_by_key('1wPEdCJgHd4-o5mV3rcOkoF47AzXEVRYrGy44yvEjK78').sheet1
    for voucher in voucher_list:
        row = [tx, membership, voucher, customer_email, formatted_date, str(phone), month, (discount_percent*.01), discount_code,
               amt, amt, method]
        sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


def post_to_rev_tracking(client, membership, voucher_list, customer_email, formatted_date, discount_code, amt,
                         discount_percent, month, method, phone):
    list_of_discount_codes = ['APPEN01', 'APPVI01', 'APPJA01', 'EMAVI01', 'EMAEN01', 'TELVI01', 'EMAENHO', 'EMAENEM',
                              'EMAVIHO', 'EMAVIEM', 'EMAEND7', 'EMAVID7', 'EMAVIWE', 'EMAENWE']

    rev_tracking_sheet = client.open_by_key('1j0hSvPRHqLvdb76iyFigcCEMQGHyS_tK4GsCRoAN0Gw').get_worksheet(1)

    for voucher in voucher_list:
        row = [membership, voucher, customer_email, formatted_date, phone, month, (discount_percent*.01), discount_code, amt,
               amt, '', method]
        rev_tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


def get_lead_owner(record_id):
    token = get_token()
    url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id +"?fields=Owner"
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    response = requests.get(url, headers=headers)
    try:
        lead_owner_id = json.loads(response.text)['data'][0]['Owner']['id']
    except Exception as e:
        lead_owner_id = 3360854000000161021 # default Owner ELSA PM
    return lead_owner_id


def convert_lead_to_deal(record_id, payment_method, amount, deal_name, voucher_list):
    lead_owner_id = get_lead_owner(record_id)
    token = get_token()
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
    except Exception as e:
        logging.exception(e)
    try:
        deal_id = json.loads(response.text)['data'][0]['Deals']
        update_deal_on_zoho(deal_id, voucher_list)
    except Exception as e:
        logging.exception(e)
    return True


def update_deal_on_zoho(record_id, voucher_list):
    token = get_token()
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
    try:
        response = requests.put(url, json=data, headers=headers)
    except Exception as e:
        logging.exception(e)
    return True


def update_payment_deal_on_zoho(record_id, voucher_list, method):
    token = get_token()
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
    except Exception as e:
        logging.error('Exception into update payment deal on zoho'.format(e))
        return False
    return True


def get_contact_id_from_deal_zoho(record_id):
    token = get_token()
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id + "?fields=Contact_Name"
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
    except Exception as e:
        logging.exception(e)
    try:
        contact_id = json.loads(response.text)['data'][0]['Contact_Name']['id']
    except Exception as e:
        contact_id = False
    return contact_id


def get_deal_from_deal_zoho(record_id):
    token = get_token()
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
    except Exception as e:
        logging.exception(e)
    try:
        deal_info = json.loads(response.text)['data'][0]
    except Exception as e:
        deal_info = False
    return deal_info


def get_info_from_contact_zoho(contact_id):
    token = get_token()
    url = "https://www.zohoapis.com/crm/v2/Contacts/" + contact_id + "?fields=Email,Phone,Full_Name"
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
    except Exception as e:
        logging.exception(e)
    try:
        info = json.loads(response.text)['data'][0]
    except Exception as e:
        info = False
    return info
