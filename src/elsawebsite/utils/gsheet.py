import datetime
import json
import logging
import os
# from functools import wraps
# from django.db.models import Q, F
from urllib import parse
import traceback
import gspread
from django.conf import settings
from oauth2client.service_account import ServiceAccountCredentials
import time as tm

from elsawebsite.utils.jsonb64encode import GET_GG_SERVICE_ACCOUNT_JSON
from elsawebsite.utils.email import hidden_email
from helper import profile as pf
from api.models import Gsheet, DbGsheet
from configuration.data import configuration, CONFIGURATION_DEV
from configuration.models import RevenueTrackingSheet
from helper.profile import create_retry_decorator, create_retry_decorator_v2
from influencers.models import Influencer

logger = logging.getLogger(__name__)

AUTOMATED_VOUCHER_RECORD_PAYPAL_NAME = settings.AUTOMATED_VOUCHER_RECORD_PAYPAL_NAME
AUTOMATED_VOUCHER_RECORD_PAYOO_ID = settings.AUTOMATED_VOUCHER_RECORD_PAYOO_ID
HUBSPOT_BACKUP_LEAD_SHEET_ID = '1NhVNzyG3SBobDLdSBknaHcsiGpUmF9FnSsEN-ioKD0w'
TRACKING_VAT = settings.TRACKING_VAT
# Remember to grant edit permission to voucher-automation@voucher-automation.iam.gserviceaccount.com
REV_TRACKING_IDs = RevenueTrackingSheet.get_all()


def get_current_year():
    return datetime.datetime.now().year


def get_rev_tracking_id():
    current_year = get_current_year()
    return REV_TRACKING_IDs.get(current_year, settings.REV_TRACKING_YEAR_ID_N)


def get_automated_voucher_record_paypal_year_sheet():
    current_year = get_current_year()
    if current_year < 2019:
        current_year = 2019
    return current_year - 2018


def get_automated_voucher_record_payoo_year_sheet():
    current_year = get_current_year()
    if current_year < 2019:
        current_year = 2019
    return current_year - 2019

def get_hubsport_year_sheet():
    current_year = get_current_year()
    return current_year - 2025


class GsheetWriter:
    @staticmethod
    def post_to_gsheet_payoo(*args, **kwargs):
        return post_to_gsheet_payoo(*args, **kwargs)

    @staticmethod
    def post_to_rev_tracking_payoo(*args, **kwargs):
        return post_to_rev_tracking_payoo(*args, **kwargs)

    @staticmethod
    def post_to_gsheet_paypal(*args, **kwargs):
        return post_to_gsheet_paypal(*args, **kwargs)

    @staticmethod
    def post_to_rev_tracking_paypal(*args, **kwargs):
        return post_to_rev_tracking_paypal(*args, **kwargs)

    @staticmethod
    def special_sheets(*args, **kwargs):
        return special_sheets(*args, **kwargs)

    @staticmethod
    def post_to_tracking_vat(*args, **kwargs):
        return post_to_tracking_vat(*args, **kwargs)

    @staticmethod
    def post_to_tracking_hubspot(*args, **kwargs):
        return post_to_tracking_hubspot(*args, **kwargs)

    @staticmethod
    def post_to_id_lead(*args, **kwargs):
        return post_to_id_lead(*args, **kwargs)


class GsheetReport:
    @staticmethod
    def post_to_gsheet_payoo(*args, **kwargs):
        return create_rows_post_to_gsheet_payoo(*args, **kwargs)

    @staticmethod
    def post_to_rev_tracking_payoo(*args, **kwargs):
        return create_rows_post_to_rev_tracking_payoo(*args, **kwargs)

    @staticmethod
    def post_to_gsheet_paypal(*args, **kwargs):
        return create_rows_post_to_gsheet_paypal(*args, **kwargs)

    @staticmethod
    def post_to_rev_tracking_paypal(*args, **kwargs):
        return create_rows_post_to_rev_tracking_paypal(*args, **kwargs)

    @staticmethod
    def special_sheets(*args, **kwargs):
        return create_rows_special_sheets(*args, **kwargs)

    @staticmethod
    def post_to_tracking_vat(*args, **kwargs):
        return create_rows_post_to_tracking_vat(*args, **kwargs)


stop_gsheet = configuration(key=CONFIGURATION_DEV).get('stop_gsheet', '') == 'stop'
stop_gsheet_affiliate = configuration(key=CONFIGURATION_DEV).get('stop_gsheet_affiliate', '') == 'stop'


def check_stop():
    if stop_gsheet:
        raise ValueError('Intended Stop')


def create_new_client():
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(GET_GG_SERVICE_ACCOUNT_JSON, scopes=scope)
    return gspread.authorize(creds)


_client = None
try:
    if settings.ENVIRON in ['DEV', 'PROD', 'STG'] and not os.getenv('IS_GITLAB_CI'):
        _client = create_new_client()
except:  # avoid error in ci
    pass

_sheets = {}


def last_exception_handler(func_name, except_str, *args, **kwargs):
    try:
        Gsheet.new(function=func_name, args_dumped=json.dumps(args), kwarg_dumped=json.dumps(kwargs),
                reason=except_str[:100])
    except:
        logger.error(f"Cannot insert gsheet fail case: {json.dumps(kwargs)}")


RETRY_TIMES = 2


def cond(e, times):
    if times >= RETRY_TIMES:
        return False
    if not isinstance(e, gspread.exceptions.APIError):
        return False
    logger.warning('Exception on gsheet, retrying')
    global _client
    _client.login()
    return True


_retry = create_retry_decorator_v2(cond, waiting_time=5, raise_ex=True, last_exception_handler=last_exception_handler,
                                   pre_run_func=check_stop)


# @create_retry_decorator(cond, waiting_time=2)
def open_sheet(sheet, worksheet=0):
    global _client
    if not _client:
        _client = create_new_client()
    else:
        try:
            if not _sheets.get(f'{sheet}__{worksheet}'):
                _sheets[f'{sheet}__{worksheet}'] = _client.open(sheet).get_worksheet(worksheet)
            return _sheets[f'{sheet}__{worksheet}']
        except gspread.exceptions.APIError:
            _client.login()
    _sheets[f'{sheet}__{worksheet}'] = _client.open(sheet).get_worksheet(worksheet)
    return _sheets[f'{sheet}__{worksheet}']


# @create_retry_decorator(cond, waiting_time=2)
def open_sheet_by_key(key, worksheet=0):
    global _client
    if not _client:
        _client = create_new_client()
    else:
        try:
            if not _sheets.get(f'{key}__{worksheet}'):
                _sheets[f'{key}__{worksheet}'] = _client.open_by_key(key).get_worksheet(worksheet)
            return _sheets[f'{key}__{worksheet}']
        except gspread.exceptions.APIError:
            _client.login()
    _sheets[f'{key}__{worksheet}'] = _client.open_by_key(key).get_worksheet(worksheet)
    return _sheets.get(f'{key}__{worksheet}')


def open_sheet_by_url(url, worksheet=0):
    global _client
    if not _client:
        _client = create_new_client()
    else:
        try:
            if not _sheets.get(f'{url}__{worksheet}'):
                _sheets[f'{url}__{worksheet}'] = _client.open_by_url(url).get_worksheet(worksheet)
            return _sheets[f'{url}__{worksheet}']
        except gspread.exceptions.APIError:
            _client.login()
    _sheets[f'{url}__{worksheet}'] = _client.open_by_url(url).get_worksheet(worksheet)
    return _sheets.get(f'{url}__{worksheet}')


def is_exist(value, url, worksheet=0):
    sheet = open_sheet_by_url(url, worksheet=worksheet)
    try:
        return sheet.find(value)
    except gspread.exceptions.CellNotFound:
        logger.info(f'{value} not exist on {url}')
        return False
    except Exception:
        logger.exception('gsheet check value exist')
        return False


def open_sheet_v0(sheet, worksheet=0):
    client = create_new_client()
    return client.open(sheet).get_worksheet(worksheet)


def open_sheet_by_key_v0(key, worksheet=0):
    client = create_new_client()
    return client.open_by_key(key).get_worksheet(worksheet)


def modify_prefix(discount_code, method):
    prefix = discount_code
    # It seems this is no longer needed
    # if method.lower() == 'payoo':
    #     prefix = f'{discount_code}PA' if discount_code != "" else 'TELVIPA'
    # elif method.lower() == 'momo':
    #     prefix = f'{discount_code}MO' if discount_code != "" else 'TELVIMO'
    # elif method.lower() == 'fundiin':
    #     prefix = f'{discount_code}FU' if discount_code != "" else 'TELVIFU'
    # elif method.lower() == 'paypal':
    #     prefix = discount_code if discount_code != 'TELVI' else 'TELVI01'
    #     prefix = prefix if prefix != 'APPVI' else 'APPVI01'
    return prefix


@pf.run_async_in_thread
def save_to_db(rows, sheet_name, email):
    email = hidden_email(email)
    try:
        DbGsheet.news(sheet_name, rows, email)
    except:
        logger.exception('gsheet save_to_db')


def _insert_rows(rows, sheet):
    # batch insert
    if len(rows) > 0:
        sheet.insert_rows(rows, row=2, value_input_option="USER_ENTERED")
    # for row in rows:
    #     sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


def create_rows_post_to_gsheet_hubspot(company_name='', client_email='', client_full_name='', client_phone_number='', job_title='', message='', ads_kwargs={}, company_kwargs={}, contact_kwargs={}, cross_object={}, **kwargs):
    rows = []
    now = datetime.datetime.now()
    formatted_date = now.strftime("%Y-%m-%d %H:%m")
    number_of_learners = contact_kwargs.get("number_of_learners")
    if number_of_learners == '':
        number_of_learners = contact_kwargs.get("number_of_students", company_kwargs.get("expected_number_of_learner"))
    row = [formatted_date, company_name, client_email, client_full_name, client_phone_number, job_title, message, contact_kwargs.get("need"), cross_object.get("country_dropdown"), contact_kwargs.get("company_size"), contact_kwargs.get("number_of_employees"), number_of_learners, cross_object.get("lead_source"), cross_object.get("sub_lead_source"), ads_kwargs.get("utm_source"), ads_kwargs.get("utm_content"), ads_kwargs.get("utm_medium"), ads_kwargs.get("utm_term"), ads_kwargs.get("utm_campaign")]
    rows.append(row)
    return rows


@_retry
def post_to_gsheet_hubspot(*args, **kwargs):
    rows = create_rows_post_to_gsheet_hubspot(*args, **kwargs)
    sheet = open_sheet_by_key(HUBSPOT_BACKUP_LEAD_SHEET_ID,
                              worksheet=get_hubsport_year_sheet())
    if HUBSPOT_BACKUP_LEAD_SHEET_ID is not None:
        _insert_rows(rows, sheet)

def create_rows_post_to_gsheet_payoo(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt, device,
                         phone, method, formatted_date='', month='', price_reducing_code='',
                         package_dict=None, lead_source='', order_id='', **kwargs):
    rows = []
    # _customer_email = hidden_email(customer_email)
    # _phone = str(phone)[:-3] + 'xxx' if len(str(phone)) > 3 else str(phone)
    if not order_id:
        order_id = tx
    if package_dict is None:
        package_dict = {}
    if not month:
        month = str(datetime.datetime.now().month)
        if formatted_date:
            _ = formatted_date.split("-")
            if len(_) > 2:
                month = _[1]
    if len(package_dict) > 0:
        prefix = modify_prefix(discount_code, method)
        for package in package_dict:
            _voucher = ', '.join(package_dict[package]['vouchers'])
            _membership = package
            _amt = package_dict[package]['usd']
            amount = package_dict[package]['amount']
            currency = package_dict[package]['currency']
            usd_ratio = package_dict[package]['usd_ratio']
            row = [tx, _membership, _voucher, parse.unquote(customer_email), formatted_date, phone, int(month),
                   (discount_percent * .01), prefix, _amt, _amt, method, price_reducing_code, lead_source,
                   amount, currency, usd_ratio, order_id]
            if 'external_vouchers' in package_dict[package]:
                external_vouchers = package_dict[package]['external_vouchers']
                provider = None
                if 'gotit' in external_vouchers:
                    provider = 'gotit'
                elif 'sodexo' in external_vouchers:
                    provider = 'sodexo'
                if provider is not None:
                    vouchers_str = str(external_vouchers[provider]['vouchers'])
                    row.append(f'[{provider}] {vouchers_str}')
                    row.append(external_vouchers[provider]['amount'])
                    row.append(amount - external_vouchers[provider]['amount'])
            rows.append(row)
    else:
        # for voucher in voucher_list:
        voucher = ', '.join(voucher_list)
        prefix = modify_prefix(discount_code, method)
        row = [tx, membership, voucher, parse.unquote(_customer_email), formatted_date, _phone, int(month),
               (discount_percent * .01), prefix, amt, amt, method, price_reducing_code, lead_source]
        rows.append(row)
    return rows


@_retry
def post_to_gsheet_payoo(*args, rerun=False, **kwargs):
    rows = create_rows_post_to_gsheet_payoo(*args, **kwargs)
    if not rerun:
        save_to_db(rows, 'post_to_gsheet_payoo', args[3])
    sheet = open_sheet_by_key(AUTOMATED_VOUCHER_RECORD_PAYOO_ID,
                              worksheet=get_automated_voucher_record_payoo_year_sheet())
    _insert_rows(rows, sheet)


def create_rows_post_to_rev_tracking_payoo(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt,
                               device, phone, method, formatted_date='', month='', price_reducing_code='',
                               package_dict=None, lead_source='', order_id='', **kwargs):
    rows = []
    if not order_id:
        order_id = tx
    if package_dict is None:
        package_dict = {}
    if not month:
        month = str(datetime.datetime.now().month)
        if formatted_date:
            _ = formatted_date.split("-")
            if len(_) > 2:
                month = _[1]
    # _customer_email = hidden_email(customer_email)
    # _phone = str(phone)[:-3] + 'xxx' if len(str(phone)) > 3 else str(phone)
    if len(package_dict) > 0:
        prefix = modify_prefix(discount_code, method)
        for package in package_dict:
            _voucher = ', '.join(package_dict[package]['vouchers'])
            _membership = package
            _amt = package_dict[package]['usd']
            amount = package_dict[package]['amount']
            currency = package_dict[package]['currency']
            usd_ratio = package_dict[package]['usd_ratio']
            row = [_membership, _voucher, parse.unquote(customer_email), formatted_date, phone, int(month), (discount_percent * .01),
                   prefix, _amt, _amt, '', method, price_reducing_code, lead_source,
                   amount, currency, usd_ratio, order_id]
            if 'external_vouchers' in package_dict[package]:
                external_vouchers = package_dict[package]['external_vouchers']
                provider = None
                if 'gotit' in external_vouchers:
                    provider = 'gotit'
                elif 'sodexo' in external_vouchers:
                    provider = 'sodexo'
                if provider is not None:
                    vouchers_str = str(external_vouchers[provider]['vouchers'])
                    row.append(f'[{provider}] {vouchers_str}')
                    row.append(external_vouchers[provider]['amount'])
                    row.append(amount - external_vouchers[provider]['amount'])
            rows.append(row)
    else:
        # for voucher in voucher_list:
        voucher = ', '.join(voucher_list)
        prefix = modify_prefix(discount_code, method)
        row = [membership, voucher, parse.unquote(_customer_email), formatted_date, _phone, int(month), (discount_percent * .01),
               prefix, amt, amt, '', method, price_reducing_code, lead_source]
        rows.append(row)
    return rows


@_retry
def post_to_rev_tracking_payoo(tx, discount_percent, voucher_list, customer_email, discount_code, membership, amt,
                               device, phone, method, formatted_date='', month='', price_reducing_code='',
                               package_dict=None, lead_source='', order_id='', rerun=False, **kwargs):
    rows = create_rows_post_to_rev_tracking_payoo(tx, discount_percent, voucher_list, customer_email,
                                                  discount_code, membership, amt, device, phone, method,
                                                  formatted_date=formatted_date, month=month,
                                                  price_reducing_code=price_reducing_code, package_dict=package_dict,
                                                  lead_source=lead_source, order_id=order_id)
    if not rerun:
        save_to_db(rows, 'post_to_rev_tracking_payoo', customer_email)
    sheet = open_sheet_by_key(get_rev_tracking_id(), worksheet=1)
    _insert_rows(rows, sheet)
    if influencer_gsheet_condition(**kwargs):
        special_sheets(tx, membership, voucher_list, customer_email, discount_code, amt, discount_percent,
                       formatted_date=formatted_date, method=method,
                       price_reducing_code=price_reducing_code, package_dict=package_dict, lead_source=lead_source)


def create_rows_post_to_gsheet_paypal(tx, discount_percent, voucher_list, customer_email, discount_code, membership,
                          amt='', formatted_date='', device='', price_reducing_code='', method='paypal',
                          package_dict=None, lead_source='', **kwargs):
    rows = []
    if package_dict is None:
        package_dict = {}
    if discount_code.startswith('LP18'):
        discount_code = f'TELVI{discount_code[4:]}'
    month = str(datetime.datetime.now().month)
    # _customer_email = hidden_email(customer_email)
    if formatted_date:
        _ = formatted_date.split("-")
        if len(_) > 2:
            month = _[1]
    if len(package_dict) > 0:
        for package in package_dict:
            _voucher = ', '.join(package_dict[package]['vouchers'])
            _membership = package
            _amt = package_dict[package]['usd']
            amount = package_dict[package]['amount']
            currency = package_dict[package]['currency']
            usd_ratio = package_dict[package]['usd_ratio']
            row = [tx, _membership, discount_percent, discount_code, _voucher, parse.unquote(customer_email),
                   formatted_date, month, "", _amt, price_reducing_code, method, lead_source,
                   amount, currency, usd_ratio]
            rows.append(row)
    else:
        # for voucher in voucher_list:
        voucher = ', '.join(voucher_list)
        row = [tx, membership, discount_percent, discount_code,
               voucher, parse.unquote(_customer_email), formatted_date, month, "", amt, price_reducing_code, method, lead_source]
        rows.append(row)
    return rows


@_retry
def post_to_gsheet_paypal(*args, rerun=False, **kwargs):
    rows = create_rows_post_to_gsheet_paypal(*args, **kwargs)
    if not rerun:
        customer_email = parse.unquote(args[3])
        save_to_db(rows, 'post_to_gsheet_paypal', customer_email)
    sheet = open_sheet(AUTOMATED_VOUCHER_RECORD_PAYPAL_NAME,
                       worksheet=get_automated_voucher_record_paypal_year_sheet())
    _insert_rows(rows, sheet)


def create_rows_post_to_rev_tracking_paypal(tx, discount_percent, voucher_list, customer_email, discount_code, membership,
                                amt='', formatted_date='', device='', price_reducing_code='', method='paypal',
                                package_dict=None, lead_source='', **kwargs):
    country = kwargs.get('country', '')
    language = kwargs.get('language', '')
    rows = []
    if package_dict is None:
        package_dict = {}
    if discount_code.startswith('LP18'):
        discount_code = f'TELVI{discount_code[4:]}'
    month = str(datetime.datetime.now().month)
    if formatted_date:
        _ = formatted_date.split("-")
        if len(_) > 2:
            month = _[1]
    gross_revenue = amt
    if device == '!iPhone':
        device = 'Android'
    else:
        device = 'iOS'
    customer_email = parse.unquote(customer_email)
    # _customer_email = hidden_email(customer_email)
    if len(package_dict) > 0:
        for package in package_dict:
            _voucher = ', '.join(package_dict[package]['vouchers'])
            _membership = package
            _amt = package_dict[package]['usd']
            amount = package_dict[package]['amount']
            currency = package_dict[package]['currency']
            usd_ratio = package_dict[package]['usd_ratio']
            row = [_membership, _voucher, customer_email, formatted_date, int(month),
                   (discount_percent * .01), discount_code, _amt, _amt, device,
                   price_reducing_code, method, lead_source,
                   amount, currency, usd_ratio,
                   country, language]
            rows.append(row)
    else:
        voucher = ', '.join(voucher_list)
        row = [membership, voucher, _customer_email, formatted_date, int(month),
               (discount_percent * .01), discount_code, amt, gross_revenue, device,
               price_reducing_code, method, lead_source,
               '', '', '',
               country, language]
        rows.append(row)
    return rows


def influencer_gsheet_condition(**kwargs):
    try:
        if kwargs.get('payment_type') in ('Renewal', 'Refunded') and \
                configuration().get('release', {}).get('stop_influencer_gsheet_renewal_refund_records'):
            return False
        return True
    except:
        return True


@_retry
def post_to_rev_tracking_paypal(tx, discount_percent, voucher_list, customer_email, discount_code, membership,
                                amt='', formatted_date='', device='', price_reducing_code='', method='paypal',
                                package_dict=None, lead_source='', worksheet=0, rerun=False, **kwargs):
    customer_email = parse.unquote(customer_email)
    rows = create_rows_post_to_rev_tracking_paypal(tx, discount_percent, voucher_list,
                                                   customer_email, discount_code, membership,
                                                   amt=amt, formatted_date=formatted_date, device=device,
                                                   price_reducing_code=price_reducing_code, method=method,
                                                   package_dict=package_dict, lead_source=lead_source, **kwargs)
    if not rerun:
        save_to_db(rows, 'post_to_rev_tracking_paypal', customer_email)
    sheet = open_sheet_by_key(get_rev_tracking_id(), worksheet=worksheet)
    _insert_rows(rows, sheet)
    if influencer_gsheet_condition(**kwargs):
        special_sheets(tx, membership, voucher_list, customer_email, discount_code,
                       amt, discount_percent, formatted_date=formatted_date, method=method,
                       price_reducing_code=price_reducing_code, package_dict=package_dict, lead_source=lead_source, **kwargs)


def create_rows_special_sheets(membership, voucher_list, customer_email, discount_code, amt, discount_percent, formatted_date='',
                   method='paypal', price_reducing_code='', package_dict=None, lead_source='', **kwargs):
    rows = []
    if package_dict is None:
        package_dict = {}
    month = str(datetime.datetime.now().month)
    year = str(datetime.datetime.now().year)
    if formatted_date:
        _ = formatted_date.split("-")
        if len(_) > 2:
            year = _[0]
            month = _[1]
    _note_ = ""
    _rev_share_ = ''
    if len(package_dict) > 0:
        for _package_ in package_dict:
            _voucher_ = ', '.join(package_dict[_package_]['vouchers'])
            _membership_ = _package_
            _amt_ = package_dict[_package_]['usd']
            _amount_ = package_dict[_package_]['amount']
            _currency_ = package_dict[_package_]['currency']
            _usd_ratio_ = package_dict[_package_]['usd_ratio']
            _row_ = [_membership_, _voucher_, customer_email, formatted_date, int(month), discount_percent,
                     _amt_, year, _note_, _rev_share_, method, price_reducing_code, lead_source,
                     _amount_, _currency_, _usd_ratio_]
            rows.append(_row_)
    else:
        _voucher_ = ', '.join(voucher_list)
        _row_ = [membership, _voucher_, customer_email, formatted_date, int(month), discount_percent,
                 amt, year, _note_, _rev_share_, method, price_reducing_code, lead_source]
        rows.append(_row_)
    return rows


@_retry
def special_sheets(tx, membership, voucher_list, customer_email, discount_code, amt, discount_percent, formatted_date='',
                   method='paypal', price_reducing_code='', package_dict=None, lead_source='', rerun=False, **kwargs):
    if stop_gsheet_affiliate:
        raise ValueError('Intended Stop')
    if package_dict is None:
        package_dict = {}
    month = str(datetime.datetime.now().month)
    if formatted_date:
        _ = formatted_date.split("-")
        if len(_) > 2:
            month = _[1]

    def write_to_gsheet(_gsheet_id):
        _sheet_ = open_sheet_by_key(_gsheet_id, worksheet=0)
        rows = create_rows_special_sheets(membership, voucher_list, customer_email, discount_code, amt,
                                                  discount_percent, formatted_date=formatted_date, method=method,
                                                  price_reducing_code=price_reducing_code, package_dict=package_dict,
                                                  lead_source=lead_source)
        if not rerun:
            save_to_db(rows, 'special_sheets', customer_email)
        _insert_rows(rows, _sheet_)

    def is_ambassador():
        if lead_source.startswith(settings.AMBASSADOR):
            return True
        return False

    if is_ambassador():
        if settings.ENVIRON != 'PROD':
            gsheet_id = '1XRse3RRgLUjQuCuTZvH8hVrT6NOBvB9imlPezNQW-t0'
        else:
            gsheet_id = '1MyciqWdc6R__H3GZruhHQLgfw21M5lUYkKHQTsB7MbE'
        write_to_gsheet(gsheet_id)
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
    # Type	Code	Email	Time/Date	Month	Discount	USD	Year	Note	Rev share
    if discount_code in influencer_rev_map_inf:
        if settings.ENVIRON != 'PROD':
            return
        write_to_gsheet(influencer_rev_map_inf[discount_code])
    elif discount_code == 'INFAYNIAU':
        if settings.ENVIRON != 'PROD':
            return
        sheet = open_sheet_by_key('1QRZq3dJ8BxVrBMOJxVC9wLLAswGMXRite2BOug6dHyo', worksheet=0)
        if membership == 'lifetime_membership':
            price = '90.26'
        elif membership == 'one_year_credit':
            price = '43.00'
        else:
            price = membership
        # for voucher in voucher_list:
        voucher = ', '.join(voucher_list)
        row = [membership, voucher, customer_email, formatted_date, price, int(month),
               method, price_reducing_code, lead_source]
        sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")
    else:
        now = datetime.datetime.now()
        month = now.strftime("%m")
        # year = now.strftime("%y")
        if discount_code in influencer_rev_map:
            if settings.ENVIRON != 'PROD':
                return
            sheet = open_sheet_by_key(influencer_rev_map[discount_code], worksheet=0)
            if len(package_dict) > 0:
                for package in package_dict:
                    _voucher = ', '.join(package_dict[package]['vouchers'])
                    _membership = package
                    _amt = package_dict[package]['usd']
                    amount = package_dict[package]['amount']
                    currency = package_dict[package]['currency']
                    usd_ratio = package_dict[package]['usd_ratio']
                    row = [_membership, _voucher, formatted_date, _amt, discount_percent, int(month),
                           method, price_reducing_code, lead_source,
                           amount, currency, usd_ratio]
                    sheet.insert_row(row, index=2)
            else:
                voucher = ', '.join(voucher_list)
                row = [membership, voucher, formatted_date, amt, discount_percent, int(month),
                       method, price_reducing_code, lead_source]
                sheet.insert_row(row, index=2)
        else:
            try:
                # influencer = Influencer.objects.get(discount_code=discount_code)
                if lead_source:
                    # influencers = Influencer.objects.filter(discount_code__contains=discount_code,
                    #                                         lead_source=lead_source)
                    # influencers = Influencer.objects.filter(
                    #     Q(discount_code__contains=discount_code) | Q(discount_code__isnull=True) | Q(discount_code=''),
                    #     lead_source=lead_source)

                    influencers = Influencer.objects.filter(lead_source=lead_source)
                    if influencers.count() > 1:
                        # influencers = influencers.filter(Q(discount_code__contains=discount_code)| Q(discount_code__isnull=True)|Q(discount_code=''))
                        influencers = influencers.filter(discount_code__contains=discount_code)
                else:
                    influencers = Influencer.objects.filter(discount_code__contains=discount_code)
                influencer = influencers.get()  # https://docs.djangoproject.com/en/3.2/ref/models/querysets/#get
                # all_discount_codes = [x.strip() for x in influencer.discount_code.split(',')]
                # if discount_code not in all_discount_codes:
                #     return
                if not influencer.gsheet_id or influencer.gsheet_id == 'need_updating':
                    # to handle manually later
                    gsheet_id = '1Hg48VC31w3MgpCX4AOICcAoOE8AHwkBr3y5HN9l7vJM'
                    write_to_gsheet(gsheet_id)
                else:
                    tmp = influencer.gsheet_id.split('/')
                    gsheet_id = tmp[0]
                    for s in tmp:
                        # if s in ('https:', 'docs.google.com', 'spreadsheets', 'd', 'edit#gid=0'):
                        #     continue
                        if len(s) > len(gsheet_id):
                            gsheet_id = s
                    write_to_gsheet(gsheet_id)
            except Influencer.DoesNotExist:
                logger.warning(f'Influencer not exist with discount_code {discount_code}')
            except Influencer.MultipleObjectsReturned:
                # to handle manually later
                logger.warning(f'Found multiple Infs with discount_code {discount_code} and lead_source {lead_source}')
                gsheet_id = '1Hg48VC31w3MgpCX4AOICcAoOE8AHwkBr3y5HN9l7vJM'
                write_to_gsheet(gsheet_id)
            except IndexError:
                logger.warning(f'Influencer not exist with discount_code {discount_code}')


def create_rows_post_to_tracking_vat(deal_date, vat_number, vat_company, vat_name, vat_address, membership, quantity, base_price, total_price, payment_method, vat_email, package_dict=None, order_no=''):
    rows = []
    if package_dict is None:
        package_dict = {}
    if len(package_dict) > 0:
        n = len(package_dict)
        remaining_amt = total_price
        for package in package_dict:
            n -= 1
            _membership = package
            _price = package_dict[package]['price']
            _quantity = package_dict[package]['quantity']
            _amt = package_dict[package]['amount']
            _amt = min(float(_amt), remaining_amt)
            if n == 0:
                _amt = remaining_amt
            remaining_amt = remaining_amt - _amt
            row = [deal_date, vat_number, vat_company, vat_name, vat_address, _membership, _quantity, _price, _amt, payment_method, vat_email, '', order_no]
            rows.append(row)
    else:
        row = [deal_date, vat_number, vat_company, vat_name, vat_address, membership, quantity, base_price, total_price, payment_method, vat_email, '', order_no]
        rows.append(row)
    return rows


@_retry
def post_to_tracking_vat(*args, rerun=False, **kwargs):
    rows = create_rows_post_to_tracking_vat(*args, **kwargs)
    # if not rerun:
    #     customer_email = args[10]
    #     save_to_db(rows, 'post_to_tracking_vat', customer_email)
    sheet = open_sheet_by_key(TRACKING_VAT, worksheet=0)
    _insert_rows(rows, sheet)


@_retry
def post_to_tracking_hubspot(gsheet_id, worksheet=0, type_of_contact=None, firstname=None, lastname=None, email=None,
                             phone=None, company=None, expected_number_of_learners=None, message=None, submitted_at=None,
                             deal_name=None, hs_forecast_amount=None, create_date=None, deal_stage=None, close_date=None
                             , rerun=False):
    tracking_sheet = open_sheet_by_key(gsheet_id, worksheet)
    if worksheet == 0:
        row = [type_of_contact, firstname, lastname, email, phone, company, expected_number_of_learners, message, submitted_at]
    else:
        row = [email, deal_name, hs_forecast_amount, create_date, deal_stage, close_date]
    tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


@_retry
def post_to_id_lead(*args, rerun=False):
    tracking_sheet = open_sheet_by_key(settings.ID_LEAD_SHEET, worksheet=0)
    row = [*args]
    tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


if __name__ == "__main__":
    _args = ('77556530X4211025X', -20, ['APPEN01CIWFDA'],
             'fordmarcos@gmail.com', 'APPEN01', 'one_year_credit', 35.99)
    _kwargs = {'formatted_date': '2019-12-20', 'device': '!iPhone'}
    post_to_rev_tracking_paypal(*_args, **_kwargs)
