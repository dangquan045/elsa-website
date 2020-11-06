from functools import wraps
import logging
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


@fake_zoho
def create_lead_crm(name, phone, email, lead_source, membership,
                    facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='', gclid_field='',
                    city='', district='', ward='',
                    post_data: dict = {},
                    query_dict: dict = {},
                    order_info: dict = {},
                    **kwargs):
    raise ValueError('Unimplemented')



@fake_zoho
def get_client_info(record_id):
    raise ValueError('Unimplemented')


@fake_zoho
def get_lead_by_lead_id(lead_id):
    raise ValueError('Unimplemented')


@fake_zoho
def get_deal_from_deal_zoho(record_id):
    raise ValueError('Unimplemented')


def get_lead_from_deal_zoho(record_id='', deal_info={}):
    if not deal_info:
        deal_info = get_deal_from_deal_zoho(record_id)
    return deal_info.get('crm_lead_id')


@fake_zoho
def get_info_from_contact_zoho(contact_id):
    raise ValueError('Unimplemented')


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
    raise ValueError('Unimplemented')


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
    raise ValueError('Unimplemented')


@fake_zoho
def get_amount_from_deal(crm_id):
    raise ValueError('Unimplemented')


@fake_zoho
def update_crm_field(crm_id, field, value, _type="LEAD", zoho_access_token=''):
    raise ValueError('Unimplemented')


@fake_zoho
def update_crm_fields(crm_id, field_value, _type="LEAD", zoho_access_token=''):
    raise ValueError('Unimplemented')


@fake_zoho
def update_crm_field_lead(crm_id, field, value, zoho_access_token=''):
    raise ValueError('Unimplemented')


@fake_zoho
def update_crm_field_deal(crm_id, field, value, zoho_access_token=''):
    raise ValueError('Unimplemented')


@fake_zoho
def update_shipment_status(crm_id, delivery_status, reason='', zoho_access_token=''):
    raise ValueError('Unimplemented')

@fake_zoho
def get_lead_owner(record_id):
    raise ValueError('Unimplemented')


@fake_zoho
def update_lead_payment_method(record_id, payment_method):
    raise ValueError('Unimplemented')


@fake_zoho
def convert_lead_to_deal(record_id, payment_method, amount, deal_name, voucher_list):
    raise ValueError('Unimplemented')


@fake_zoho
def update_lead_address(record_id, street, date, city='', district='', ward=''):
    raise ValueError('Unimplemented')


@fake_zoho
def update_lead_street(record_id, street):
    raise ValueError('Unimplemented')


@fake_zoho
def update_deal_on_zoho(record_id, voucher_list, method='online'):
    raise ValueError('Unimplemented')


@fake_zoho
def update_payment_deal_on_zoho(record_id, voucher_list, method):
    raise ValueError('Unimplemented')


@fake_zoho
def get_contact_id_from_deal_zoho(record_id):
    raise ValueError('Unimplemented')
