import json
import os
import logging
import gspread
import datetime

from django.conf import settings
from oauth2client.service_account import ServiceAccountCredentials

from api.models import Gsheet
from helper.profile import create_retry_decorator
from influencers.models import Influencer
logger = logging.getLogger('logdna')

list_of_discount_codes = ['APPEN01', 'APPVI01', 'APPJA01', 'EMAVI01', 'EMAEN01', 'TELVI01', 'EMAENHO',
                          'EMAENEM', 'EMAVIHO', 'EMAVIEM', 'EMAEND7', 'EMAVID7', 'EMAVIWE', 'EMAENWE']

CURRENT_YEAR = datetime.datetime.now().year
if CURRENT_YEAR < 2019:
    CURRENT_YEAR = 2019

if settings.ENVIRON == 'PROD':
    AUTOMATED_VOUCHER_RECORD_PAYPAL_NAME = 'Automated Voucher Record'
    AUTOMATED_VOUCHER_RECORD_PAYPAL_YEAR_SHEETs = {
        2019: 0,
        2020: 1,
        2018: 2,
    }
    AUTOMATED_VOUCHER_RECORD_PAYPAL_YEAR_SHEET = AUTOMATED_VOUCHER_RECORD_PAYPAL_YEAR_SHEETs[CURRENT_YEAR]

    AUTOMATED_VOUCHER_RECORD_PAYOO_ID = '1wPEdCJgHd4-o5mV3rcOkoF47AzXEVRYrGy44yvEjK78'
    AUTOMATED_VOUCHER_RECORD_PAYOO_YEAR_SHEETs = {
        2019: 0,
        2020: 1,
    }
    AUTOMATED_VOUCHER_RECORD_PAYOO_YEAR_SHEET = AUTOMATED_VOUCHER_RECORD_PAYOO_YEAR_SHEETs[CURRENT_YEAR]

    REV_TRACKING_YEAR_IDs = {
        2019: '1j0hSvPRHqLvdb76iyFigcCEMQGHyS_tK4GsCRoAN0Gw',
        2020: '1jxxmb4TdN_hB75CcQmMZxz6sCaOLe9hiNH1Ag5c5RPE',
    }
    REV_TRACKING_ID = REV_TRACKING_YEAR_IDs[CURRENT_YEAR]
else:
    AUTOMATED_VOUCHER_RECORD_PAYPAL_NAME = 'Copy of Automated Voucher Record'
    AUTOMATED_VOUCHER_RECORD_PAYPAL_YEAR_SHEETs = {
        2019: 0,
        2020: 1,
        2018: 2,
    }
    AUTOMATED_VOUCHER_RECORD_PAYPAL_YEAR_SHEET = AUTOMATED_VOUCHER_RECORD_PAYPAL_YEAR_SHEETs[CURRENT_YEAR]

    AUTOMATED_VOUCHER_RECORD_PAYOO_ID = '1UBIJDKmfavW-6Q9pHKn0nGhE-XjHPPdvzDf_cgTDauM'
    AUTOMATED_VOUCHER_RECORD_PAYOO_YEAR_SHEETs = {
        2019: 0,
        2020: 1,
    }
    AUTOMATED_VOUCHER_RECORD_PAYOO_YEAR_SHEET = AUTOMATED_VOUCHER_RECORD_PAYOO_YEAR_SHEETs[CURRENT_YEAR]

    REV_TRACKING_YEAR_IDs = {
        2019: '1ghu9RqtHvMCjxqa7P-iTZffqGa6qjLi9ybnKTHyJ-R4',
        2020: '1ghu9RqtHvMCjxqa7P-iTZffqGa6qjLi9ybnKTHyJ-R4',
    }
    REV_TRACKING_ID = REV_TRACKING_YEAR_IDs[CURRENT_YEAR]

logger.info(f'''USING GSHEET FOR YEAR {CURRENT_YEAR}:
AUTOMATED_VOUCHER_RECORD_PAYPAL_YEAR_SHEET: {AUTOMATED_VOUCHER_RECORD_PAYPAL_YEAR_SHEET}
AUTOMATED_VOUCHER_RECORD_PAYOO_YEAR_SHEET : {AUTOMATED_VOUCHER_RECORD_PAYOO_YEAR_SHEET}
REV_TRACKING_ID: {REV_TRACKING_ID}
''')


class GsheetWriter:
    @staticmethod
    def post_to_gsheet_payoo(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt, device,
                             phone,
                             method, formatted_date='', month='', price_reducing_code=''):
        return post_to_gsheet_payoo(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt, device, phone,
                         method, formatted_date=formatted_date, month=month, price_reducing_code=price_reducing_code)

    @staticmethod
    def post_to_rev_tracking_payoo(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt,
                                   device, phone,
                                   method, formatted_date='', month='', price_reducing_code=''):
        return post_to_rev_tracking_payoo(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt, device, phone,
                               method, formatted_date=formatted_date, month=month, price_reducing_code=price_reducing_code)

    @staticmethod
    def post_to_gsheet_paypal(tx, discount_percent, voucher_list, customer_email, discount_code, membership,
                          amt='', formatted_date='', device='',  price_reducing_code=''):
        return post_to_gsheet_paypal(tx, discount_percent, voucher_list, customer_email, discount_code, membership,
                          amt=amt, formatted_date=formatted_date, device=device,  price_reducing_code=price_reducing_code)

    @staticmethod
    def post_to_rev_tracking_paypal(tx, discount_percent, voucher_list, customer_email, discount_code, membership,
                                amt='', formatted_date='',
                                device='',  price_reducing_code=''):
        return post_to_rev_tracking_paypal(tx, discount_percent, voucher_list, customer_email, discount_code, membership,
                                amt=amt, formatted_date=formatted_date,
                                device=device,  price_reducing_code=price_reducing_code)



def create_new_client():
    DIRNAME = os.path.dirname(os.path.dirname(__file__))
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_name(
        os.path.join(DIRNAME, 'client_secret.json'), scope)
    return gspread.authorize(creds)


_client = create_new_client()


def last_exception_handler(func_name, except_str, *args, **kwargs):
    logger.warning('Gheet writing exception, saving the case to database')
    Gsheet.new(function=func_name, args_dumped=json.dumps(args), kwarg_dumped=json.dumps(kwargs), reason=except_str[:100])


def cond(e, times):
    if times >= 3:
        return False
    if not isinstance(e, gspread.exceptions.APIError):
        return False
    logger.warning('Exception on gsheet, retrying')
    return True


_retry = create_retry_decorator(cond, waiting_time=5, raise_ex=True, last_exception_handler=last_exception_handler)


# @create_retry_decorator(cond, waiting_time=2)
def open_sheet(sheet, worksheet=0):
    global _client
    if not _client:
        _client = create_new_client()
    else:
        try:
            return _client.open(sheet).get_worksheet(worksheet)
        except gspread.exceptions.APIError:
            _client.login()
    return _client.open(sheet).get_worksheet(worksheet)


# @create_retry_decorator(cond, waiting_time=2)
def open_sheet_by_key(key, worksheet=0):
    global _client
    if not _client:
        _client = create_new_client()
    else:
        try:
            return _client.open_by_key(key).get_worksheet(worksheet)
        except gspread.exceptions.APIError:
            _client.login()
    return _client.open_by_key(key).get_worksheet(worksheet)


def open_sheet_v0(sheet, worksheet=0):
    client = create_new_client()
    return client.open(sheet).get_worksheet(worksheet)


def open_sheet_by_key_v0(key, worksheet=0):
    client = create_new_client()
    return client.open_by_key(key).get_worksheet(worksheet)


@_retry
def post_to_gsheet_payoo(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt, device, phone,
                         method, formatted_date='', month='', price_reducing_code=''):
    sheet = open_sheet_by_key(AUTOMATED_VOUCHER_RECORD_PAYOO_ID,
                              worksheet=AUTOMATED_VOUCHER_RECORD_PAYOO_YEAR_SHEET)
    for voucher in voucher_list:
        row = [tx, membership, voucher, customer_email, formatted_date, str(phone), month, (discount_percent*.01), discount_code,
               amt, amt, method, price_reducing_code]
        sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


@_retry
def post_to_rev_tracking_payoo(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt, device, phone,
                               method, formatted_date='', month='', price_reducing_code=''):

    rev_tracking_sheet = open_sheet_by_key(REV_TRACKING_ID, worksheet=1)
    for voucher in voucher_list:
        row = [membership, voucher, customer_email, formatted_date, phone, month, (discount_percent*.01), discount_code, amt,
               amt, '', method, price_reducing_code]
        rev_tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


@_retry
def post_to_gsheet_paypal(tx, discount_percent, voucher_list, customer_email, discount_code, membership,
                          amt='', formatted_date='', device='',  price_reducing_code=''):
    sheet = open_sheet(AUTOMATED_VOUCHER_RECORD_PAYPAL_NAME,
                       worksheet=AUTOMATED_VOUCHER_RECORD_PAYPAL_YEAR_SHEET)
    month = sheet.cell(2, 8, value_render_option='FORMULA').value
    for voucher in voucher_list:
        row = [tx, membership, discount_percent, discount_code,
               voucher, customer_email, formatted_date, month, "", amt, price_reducing_code]
        sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


@_retry
def post_to_rev_tracking_paypal(tx, discount_percent, voucher_list, customer_email, discount_code, membership,
                                amt='', formatted_date='',
                                device='',  price_reducing_code=''):
    rev_tracking_sheet = open_sheet_by_key(REV_TRACKING_ID, worksheet=0)
    month = rev_tracking_sheet.cell(2, 5, value_render_option='FORMULA').value
    gross_revenue = rev_tracking_sheet.cell(2, 9, value_render_option='FORMULA').value
    if device == '!iPhone':
        device = 'Android'
    else:
        device = 'iOS'

    for voucher in voucher_list:
        row = [membership, voucher, customer_email, formatted_date, month,
               (discount_percent*.01), discount_code, amt, gross_revenue, device, price_reducing_code]
        rev_tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")
    special_sheets(membership, voucher_list, customer_email, discount_code,
                   amt, discount_percent, formatted_date=formatted_date)


@_retry
def special_sheets(membership, voucher_list, customer_email, discount_code, amt, discount_percent, formatted_date=''):
    if settings.ENVIRON != 'PROD':
        return
    influencer_rev_map_inf = {
        'INFKINYJA': '1b20UK8Az-8HrDvT1TXeozHLd-LlBjAAQnKtJZhJyDME',
        'INFSABA': '1mxcRZc1XUlHv5d9U11w_KBKustc53QM5svxit8o_pVk',
    }
    influencer_rev_map = {
        'INFAYNIAU': '1QRZq3dJ8BxVrBMOJxVC9wLLAswGMXRite2BOug6dHyo',
        'BDVNDX': '1bVuL0Mpa-VTZ-o7RoXkBcxnQSshHHpDnwJHu3kcqRaQ',
        'BDVNCLVS': '1wQ3S4MU0kQ_vNEYd451f6nPCUd4Y18KrVUjuBzjwBZQ',
        'BDVNHANNAH': '1XSbFA0HysIgnoGAILj6GQvon8ML_ORJtDqgMMRAJREA',
        'INFHOCLVN': '1RDO13mQGmk6w7HdMFqozNnJ-lgp6eE5OSROVjXXaY3I',
        'INFLEKHVN': '1Y9kIC4_7X9Kiiqou3HKBB7Ki7A23KQp6SBw88zA4WUk',
        'INFSINGEN': '1P_k9Yjxzem6mFnTG14c2TyO1AGA16VdFFrCcsvfriGk',
        'INFHTAVN': '19C_6wyTt3yJ_jhCkQSdYortB3rcbAkklyauVqcTK5Ao',
        'INFTHUYVN': '1KXAXNamYEuWk6jY96iuJl6y_9tXSXgliGgrBqACrBSk',
        'INFNTMDVN': '1EkQ-zRQn8kv9rjigLyBDOE_OIG4qKktpkDRqSIdZSnk',
        'INFHTVLVN': '1AigCqu0Y-7-RoawfwyNpNHdjWH4Vxrrd1JAy87Szw1s',
    }

    if discount_code in influencer_rev_map_inf:
        sheet = open_sheet_by_key(influencer_rev_map_inf[discount_code], worksheet=0)
        month = sheet.cell(2, 5, value_render_option='FORMULA').value
        discount = sheet.cell(2, 6, value_render_option='FORMULA').value
        usd = sheet.cell(2, 7, value_render_option='FORMULA').value
        year = sheet.cell(2, 8, value_render_option='FORMULA').value
        note = ""
        rev_share = sheet.cell(2, 10, value_render_option='FORMULA').value
        for voucher in voucher_list:
            row = [membership, voucher, customer_email,
                   formatted_date, month, discount, usd, year, note, rev_share]
            sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")
    elif discount_code == 'INFAYNIAU':
        sheet = open_sheet_by_key('1QRZq3dJ8BxVrBMOJxVC9wLLAswGMXRite2BOug6dHyo', worksheet=0)
        month = sheet.cell(2, 6, value_render_option='FORMULA').value
        if membership == 'lifetime_membership':
            price = '90.26'
        elif membership == 'one_year_credit':
            price = '43.00'
        else:
            price = membership
        for voucher in voucher_list:
            row = [membership, voucher, customer_email, formatted_date, price, month]
            sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")
    else:
        now = datetime.datetime.now()
        month = now.strftime("%m")
        year = now.strftime("%y")
        if discount_code in influencer_rev_map:
            sheet = open_sheet_by_key(influencer_rev_map[discount_code], worksheet=0)
            for voucher in voucher_list:
                row = [membership, voucher, formatted_date, amt, discount_percent, month, "PayPal"]
                sheet.insert_row(row, index=2)
        else:
            try:
                influencer = Influencer.objects.get(discount_code=discount_code)
                sheet = open_sheet_by_key(influencer.gsheet_id, worksheet=0)
                rev_share = sheet.cell(2, 10, value_render_option='FORMULA').value
                for voucher in voucher_list:
                    row = [membership, voucher, "", formatted_date,
                           month, "", amt, year, "", rev_share]
                    sheet.insert_row(row, index=2)
            except Influencer.DoesNotExist:
                logger.warning(f'Influencer not exist with discount_code {discount_code}')


if __name__ == "__main__":
    _args = ('77556530X4211025X', -20, ['APPEN01CIWFDA'],
            'fordmarcos@gmail.com', 'APPEN01', 'one_year_credit', 35.99)
    _kwargs = {'formatted_date': '2019-12-20', 'device': '!iPhone'}
    post_to_rev_tracking_paypal(*_args, **_kwargs)
