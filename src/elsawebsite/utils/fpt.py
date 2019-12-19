import os
import requests
import json
import logging
from django.conf import settings
from dhl.models import Shipment
logger = logging.getLogger('logdna')

__all__ = ['send_to_fpt', 'send_to_fpt_cod']


def login_to_fpt():
    # TODO: add fpt token table to save token an reused
    FPT_LOGIN_URL = settings.SMS_SERVICE_URL + '/api/v1/login'
    body = {"email": 'admin@gmail.com', "password": '123456'}
    token = ''
    try:
        response = requests.post(FPT_LOGIN_URL, json=body)
        res = response.json()
        if res['status'] == 'success':
            token = res['data']['token']
    except Exception as e:
        token = ''
        logger.exception('login_to_fpt')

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
            logger.info(f'send_to_fpt_cod: body {body} and {response.json()}')
            if response.json()['data'] is not None:
                order_id = response.json()['data']['id']
                t = Shipment.objects.get(dhl_id="VNBWA" + deal_id)
                if not t.fpt_sms_order_id:
                    t.fpt_sms_order_id = order_id
                    t.save()
        except Shipment.DoesNotExist:
            logger.warning(f'send_to_fpt_cod: dhl_id VNBWA{deal_id} not in Shipment table')
        except Exception as e:
            logger.exception('send_to_fpt_cod')


def update_sms_delivery_status(crm_id, delivery_status, delivery_message, token=login_to_fpt()):
    try:
        t = Shipment.objects.get(dhl_id="VNBWA" + crm_id)
        order_id = t.fpt_sms_order_id
        # token = login_to_fpt()
        logger.info(f'update_sms_delivery_status: crm_id {crm_id} - sms_order_id {order_id}')
        if order_id and delivery_message != t.delivery_message:
            if token:
                fpt_api_url = f'{settings.SMS_SERVICE_URL}/{order_id}/update-delivery-status'
                body = {"delivery_status": delivery_message}
                headers = {"Authorization": 'Bearer %s' % token}
                response = requests.post(fpt_api_url, headers=headers, json=body)
                logger.info(f'update_sms_delivery_status: {response.text}')
                if response:
                    t.delivery_status = delivery_status
                    t.delivery_message = delivery_message
                    t.save()
    except Shipment.DoesNotExist:
        logger.warning(f'update_sms_delivery_status: dhl_id VNBWA{crm_id} not in Shipment table')
    except Exception as e:
        logger.exception('update_sms_delivery_status')
