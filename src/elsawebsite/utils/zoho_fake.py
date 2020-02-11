import datetime
import time
import random
import uuid
import json
from functools import wraps
from contextlib import contextmanager

import requests
import logging
from zohoelsa.models import Token, Leads, LeadsFake
from elsawebsite.exception import RefreshTokenError

logger = logging.getLogger('logdna')


__all__ = ['convert_lead_to_deal', 'update_payment_deal_on_zoho', 'update_deal_on_zoho', 'get_contact_id_from_deal_zoho',
            'update_lead_street', 'update_lead_address', 'update_shipment_status', 'update_crm_field']



def convert_lead_to_deal(*args, **kwargs):
    # record_id, payment_method, amount, deal_name, voucher_list
    """
    Close Won a lead
    """
    try:
        record_id = args[0] if args[0] else ''
        payment_method = args[1] if args[1] else ''
        amount = args[2] if args[2] else ''
        deal_name = args[3] if args[3] else ''
        voucher_list = args[4] if args[4] else ''
    except Exception as e:
        logger.exception(f'convert_lead_to_deal PASS PARAMS FAIL with NONZOHO lead_id {args[0]}, deal_name {args[1]}')
        return False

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
    try:
        lead_fake = LeadsFake.objects.get(crmid_fake=record_id)
        lead_fake.extra_crmid = json.dumps(data)
        lead_fake.save()
        logger.info(f'convert_lead_to_deal with NONZOHO lead_id {record_id}, deal_name {deal_name} update successfully')
    except Exception as e:
        logger.exception(f'convert_lead_to_deal with NONZOHO lead_id {record_id}, deal_name {deal_name}')
        return False
    return True

def update_payment_deal_on_zoho(*args, **kwargs):
    """
    Close Won a deal
    :param: record_id, voucher_list, method
    """
    try:
        record_id = args[0] if args[0] else ''
        voucher_list = args[1] if args[1] else ''
        method = args[2]
    except Exception as e:
        logger.exception(f'update_payment_deal_on_zoho PASS PARAMS FAIL with NONZOHO lead_id {args[0]}, voucher_list {args[1]}')
        return False

    code = ', '.join(voucher_list)
    closing_date = now.strftime("%Y-%m-%d"),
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
        lead_fake = LeadsFake.objects.get(crmid_fake=record_id)
        lead_fake.extra_crmid = json.dumps(data)
        lead_fake.save()
    except Exception as e:
        logger.exception(f'update_payment_deal_on_zoho with NONZOHO deal_id {record_id} voucher_list {voucher_list}')
        return False
    
    return True

def update_deal_on_zoho(*args, **kwargs):
    """
    Close Won a deal
    :param: record_id, voucher_list
    """
    try:
        record_id = args[0] if args[0] else ''
        voucher_list = args[1] if args[1] else ''
    except Exception as e:
        logger.exception(f'update_deal_on_zoho PASS PARAMS FAIL with NONZOHO lead_id {args[0]}, voucher_list {args[1]}')
        return False
    
    closing_date = now.strftime("%Y-%m-%d")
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
        lead_fake = LeadsFake.objects.get(crmid_fake=record_id)
        lead_fake.extra_crmid = json.dumps(data)
        lead_fake.save()
    except Exception as e:
        logger.exception(f'update_deal_on_zoho with NONZOHO deal_id {record_id} voucher_list {voucher_list}')
        return False
    return True

def get_contact_id_from_deal_zoho(*args, **kwargs):
    '''
    :param: record_id
    '''
    try:
        record_id = args[0] if args[0] else ''
    except Exception as e:
        logger.exception(f'get_contact_id_from_deal_zoho PASS PARAMS FAIL with NONZOHO lead_id {args[0]}')
        return False

    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id + "?fields=Contact_Name"
    
    data = {
        "url": url
    }
    contact_id = ''

    try:
        lead_fake = LeadsFake.objects.get(crmid_fake=record_id)
        lead_fake.extra_crmid = json.dumps(data)
        lead_fake.save()
        logger.info(f'get_contact_id_from_deal_zoho deal_id {record_id} save into db successfully')
    except Exception as e:
        logger.exception(f'get_contact_id_from_deal_zoho deal_id {record_id}')
        contact_id = False
    
    return contact_id

def update_lead_street(*args, **kwargs):
    '''
    :param: record_id, street
    '''

    try:
        record_id = args[0] if args[0] else ''
        street = args[1] if args[1] else ''
    except Exception as e:
        logger.exception(f'update_lead_street PASS PARAMS FAIL with NONZOHO lead_id {args[0]}')
        return False

    data = {
        "data": [{"Street": street, }],
        "wf_trigger": "true"
    }
    try:
        lead_fake = LeadsFake.objects.get(crmid_fake=record_id)
        lead_fake.extra_crmid = json.dumps(data)
        lead_fake.save()
        logger.info(f'update_lead_street deal_id {record_id} save into db successfully')
    except Exception as e:
        logger.exception(f'update_lead_street deal_id {record_id}')
        return False

    return True

def update_lead_address(*args, **kwargs):
    '''
    :param: record_id, street, date, city='', district='', ward=''
    '''
    try:
        record_id = args[0] if args[0] else ''
        street = args[1] if args[1] else ''
        date = args[2] if args[2] else ''
        city = args[3] if args[3] else ''
        district = args[4] if args[4] else ''
        ward = args[5] if args[5] else ''
    except Exception as e:
        logger.exception(f'update_lead_address PASS PARAMS FAIL with NONZOHO lead_id {args[0]}')
        return False
    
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
    try:
        lead_fake = LeadsFake.objects.get(crmid_fake=record_id)
        lead_fake.extra_crmid = json.dumps(data)
        lead_fake.save()
        logger.info(f'update_lead_address deal_id {record_id} save into db successfully')
    except Exception as e:
        logger.exception(f'update_lead_address deal_id {record_id}')
        return False
    
    return True

def update_shipment_status(*args, **kwargs):
    '''
    :param: crm_id, delivery_status, reason='', zoho_access_token=''
    '''
    try:
        crm_id = args[0] if args[0] else ''
        delivery_status = args[1] if args[1] else ''
        reason = args[2] if args[2] else ''
        zoho_access_token = args[3] if args[3] else ''
    except Exception as e:
        logger.exception(f'update_shipment_status PASS PARAMS FAIL with NONZOHO lead_id {args[0]}')
        return False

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
        try:
            lead_fake = LeadsFake.objects.get(crmid_fake=crm_id)
            lead_fake.extra_crmid = json.dumps(data)
            lead_fake.save()
            logger.info(f'update_shipment_status deal_id {crm_id} save into db successfully')
        except Exception as e:
            logger.exception(f'update_shipment_status deal_id {crm_id}')
            return False

        return True

def update_crm_field(crm_id, field, value, _type="LEAD", zoho_access_token=''):
    '''
    param: crm_id, field, value, _type="LEAD", zoho_access_token=''
    '''
    data = {
        "data": [
            {
                field: value,
            }
        ],
        "wf_trigger": "true"
    }

    try:
        lead_fake = LeadsFake.objects.get(crmid_fake=crm_id)
        lead_fake.extra_crmid = json.dumps(data)
        lead_fake.save()
        logger.info(f'update_crm_field deal_id {crm_id} save into db successfully')
    except Exception as e:
        logger.exception(f'update_crm_field deal_id {crm_id}')
        return False

    return True

def update_lead_payment_method(*args, **kwargs):
    try:
        record_id = args[0] if args[0] else ''
        payment_method = args[1] if args[1] else ''
    except Exception as e:
        pass

    return update_crm_field(record_id, 'Payment_method', payment_method, _type="LEAD")


def update_crm_field_deal(*args, **kwargs):
    zoho_access_token = ''

    try:
        crm_id = args[0] if args[0] else ''
        field = args[1] if args[1] else ''
        value = args[2] if args[2] else ''
    except Exception as e:
        pass

    return update_crm_field(crm_id, field, value, _type="DEAL", zoho_access_token=zoho_access_token)


def update_crm_field_lead(*args, **kwargs):
    zoho_access_token = ''
    try:
        crm_id = args[0] if args[0] else ''
        field = args[1] if args[1] else ''
        value = args[2] if args[2] else ''
    except Exception as e:
        pass

    '''
    :param: crm_id, field, value, zoho_access_token=''
    '''
    return update_crm_field(crm_id, field, value, _type="LEAD", zoho_access_token=zoho_access_token)

def retry_put_zoho_with_new_token(*args, **kwargs):
    pass

def get_info_from_contact_zoho(*args, **kwargs):
    pass

def get_deal_from_deal_zoho(*args, **kwargs):
    pass

def get_lead_by_lead_id(*args, **kwargs):
    pass

def get_client_info(*args, **kwargs):
    pass

def get_lead_owner(*args, **kwargs):
    pass