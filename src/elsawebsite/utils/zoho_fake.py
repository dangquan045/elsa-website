import datetime
import time
from functools import wraps
from contextlib import contextmanager

import logging

logger = logging.getLogger(__name__)


__all__ = ['convert_lead_to_deal', 'update_payment_deal_on_zoho', 'update_deal_on_zoho', 'get_contact_id_from_deal_zoho',
            'update_lead_street', 'update_lead_address', 'update_shipment_status', 'update_crm_field',
            'update_lead_payment_method', 'update_crm_field_deal', 'update_crm_field_lead', 'get_deal_from_deal_zoho',
            'get_lead_by_lead_id', 'get_client_info', 'get_lead_owner'
        ]


def convert_lead_to_deal(record_id, payment_method, amount, deal_name, voucher_list, **kwargs):
    # record_id, payment_method, amount, deal_name, voucher_list
    """
    Close Won a lead
    """
    now = datetime.datetime.now()
    closing_date = now.strftime("%Y-%m-%d")
    code = ', '.join(voucher_list)
    data = {
        "data": [
            {
                "overwrite": True,
                "assign_to": 'NONZOHO',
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
    return True


def update_payment_deal_on_zoho(record_id, voucher_list, method):
    """
    Close Won a deal
    :param: record_id, voucher_list, method
    """
    payload = {}
    code = ', '.join(voucher_list)
    now = datetime.datetime.now()
    closing_date = now.strftime("%Y-%m-%d"),
    data = {
        "data": [
            {
                "Closing_Date": closing_date,
                "Stage": 'Closed Won',
                "Code": str(code),
                "Payment_method": method
            }
        ]
    }
    return True


def update_deal_on_zoho(record_id, voucher_list):
    """
    Close Won a deal
    :param: record_id, voucher_list
    """
    payload = {}
    now = datetime.datetime.now()
    closing_date = now.strftime("%Y-%m-%d")
    code = ', '.join(voucher_list)
    data = {
        "data": [
            {
                "Closing_Date": closing_date,
                "Stage": 'Closed Won',
                "Code": str(code),
                'created_time': int(time.time())
            }
        ]
    }
    return True


def get_contact_id_from_deal_zoho(record_id):
    '''
    :param: record_id
    '''
    payload = {}
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id + "?fields=Contact_Name"

    data = {
        "url": url
    }
    contact_id = ''
    return True


def update_lead_street(record_id, street):
    '''
    :param: record_id, street
    '''
    payload =  {}
    data = {
        "data": [{"Street": street, }],
        "wf_trigger": "true"
    }
    return True


def update_lead_address(record_id, street, date, city='', district='', ward=''):
    '''
    :param: record_id, street, date, city='', district='', ward=''
    '''
    payload = {}
    data = {
        "data": [{
            "Street": street,
            "Description": date,
            "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
            "City": city,
            "District": district,
            "Ward": ward,
        }],
        "wf_trigger": "true"
    }
    return True


def update_shipment_status(crm_id, delivery_status, reason='', zoho_access_token=''):
    '''
    :param: crm_id, delivery_status, reason='', zoho_access_token=''
    '''
    payload = {}
    if delivery_status:
        data = {
            "data": [
                {
                    "Delivery_Status": delivery_status,
                    "Reason_1": reason,
                }
            ],
            "wf_trigger": "true"
        }
        return True


def update_crm_fields(crm_id, field_value, _type="LEAD", data={}):
    payload = {}
    crm_data = {
        "data": [
            {
                **field_value
            }
        ],
        "wf_trigger": "true",
        "trigger": "update_crm_fields"
    }

    return True


def update_crm_field(crm_id, field, value, _type="LEAD", data={}):
    '''
    param: crm_id, field, value, _type="LEAD", zoho_access_token=''
    '''
    payload = {}
    data = {
        "data": [
            {
                field: value,
            }
        ],
        "wf_trigger": "true"
    }

    return True


def update_lead_payment_method(record_id, payment_method):
    return update_crm_field(record_id, 'Payment_method', payment_method, _type="LEAD")


def update_crm_field_deal(crm_id, field, value, zoho_access_token=''):
    return update_crm_field(crm_id, field, value, _type="DEAL", zoho_access_token=zoho_access_token)


def update_crm_field_lead(crm_id, field, value, zoho_access_token=''):
    return update_crm_field(crm_id, field, value, _type="LEAD", zoho_access_token=zoho_access_token)


def get_deal_from_deal_zoho(record_id):
    pass


def get_lead_by_lead_id(lead_id, token):
    pass


def get_client_info(record_id):
    pass


def get_lead_owner(record_id):
    pass
