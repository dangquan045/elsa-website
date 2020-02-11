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


__all__ = ['convert_lead_to_deal', 'update_payment_deal_on_zoho', 'update_deal_on_zoho']



def convert_lead_to_deal(*args, **kwargs):
    # record_id, payment_method, amount, deal_name, voucher_list
    """
    Close Won a lead
    """
    try:
        record_id = args[0]
        payment_method = args[1]
        amount = args[2]
        deal_name = args[3]
        voucher_list = args[4]
    except Exception as e:
        logger.exception(f'convert_lead_to_deal PASS PARAMS FAIL with NONZOHO lead_id {record_id}, deal_name {deal_name}')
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
        record_id = args[0]
        voucher_list = args[1]
        method = args[2]
    except Exception as e:
        logger.exception(f'update_payment_deal_on_zoho PASS PARAMS FAIL with NONZOHO lead_id {record_id}, voucher_list {voucher_list}')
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


def update_deal_on_zoho():
    """
    Close Won a deal
    :param: record_id, voucher_list
    """
    try:
        record_id = args[0]
        voucher_list = args[1]
    except Exception as e:
        logger.exception(f'update_deal_on_zoho PASS PARAMS FAIL with NONZOHO lead_id {record_id}, voucher_list {voucher_list}')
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

