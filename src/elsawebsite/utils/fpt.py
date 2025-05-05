from datetime import datetime, timedelta
import random
import time

import requests
import json
import logging
from django.conf import settings
from dhl.models import Shipment
from helper import profile as pf
logger = logging.getLogger(__name__)

__all__ = ['send_to_fpt', 'send_to_fpt_cod', 'FPT']
_next_login_time = (datetime.now() + timedelta(seconds=3000)).strftime('%Y%m%d-%H:%M:%S')


_fpt_token = None

def get_token():
    """
    Get a token from FPT SMS server.
    Returns a valid token string if successful.
    Raises an exception if unable to get a token for any reason.
    No retry logic is handled here - retries should be managed by the caller.
    """
    global _next_login_time
    fpt_login_url = settings.SMS_SERVICE_URL + '/api/v1/login'
    body = {"email": settings.SMS_SERVER_EMAIL, "password": settings.SMS_SERVER_PASSWORD}
    try:
        response = requests.post(fpt_login_url, json=body)

        res = response.json()
        if res['status'] == 'success':
            token = res['data']['token']
            _expire = max(int(res['data'].get('expires_in', 3600)), 10)
            _next_login_time = (datetime.now() + timedelta(seconds=_expire)).strftime('%Y%m%d-%H:%M:%S')
            logger.info(f'GET /api/v1/login: Token retrieved successfully, expires at: {_next_login_time}')
            return token
        else:
            raise ValueError('Cannot get access_token from fpt-sms service')
    except json.decoder.JSONDecodeError as jde:
        logger.exception('GET /api/v1/login: Cannot decode JSON response')
        raise jde
    except Exception as e:
        logger.exception('GET /api/v1/login: Failed to get access_token from fpt-sms service')
        raise e

def get_fpt_token():
    """
    Get FPT token with safeguards against None token returns.
    Returns the token if successful, or None if token retrieval failed.
    """
    global _fpt_token
    if _fpt_token is None or _next_login_time < datetime.now().strftime('%Y%m%d-%H:%M:%S'):
        token = login_to_fpt()
        if token:  # Only update global token if we got a valid one
            _fpt_token = token
    return _fpt_token

# Track login attempts to prevent concurrent login operations
login_attempts = []
# Maximum number of retries before giving up
MAX_RETRIES = 3


def login_to_fpt(retry=0):
    """
    Login to FPT SMS service with improved retry logic and error handling.
    Returns token string if successful, None if failed after maximum retries.
    """
    global login_attempts, _fpt_token
    
    # If other threads are already trying to login, wait for them
    if len(login_attempts) > 0:
        wait_start = datetime.now()
        while len(login_attempts) > 0:
            logger.info('Waiting for other process to get access_token request.')
            # Add timeout to prevent deadlock (30 seconds max wait)
            if (datetime.now() - wait_start).total_seconds() > 30:
                logger.warning('Timed out waiting for other get access_token attempts.')
                break
            time.sleep(1 + round(random.random(), 3)) 
        logger.info('Finished waiting for other process to get access_token request.')
        if _fpt_token is not None:
            return _fpt_token

    # Check if maximum retries reached
    if retry >= MAX_RETRIES:
        logger.error(f'Maximum retry attempts: ({MAX_RETRIES}) reached. Giving up.')
        return None

    # Track this login attempt
    login_attempts.append(1)
    logger.info(f'Attempt to get access_token from fpt-sms ({retry+1}/{MAX_RETRIES})')
    
    try:
        token = get_token()
        login_attempts.clear()
        return token
    except Exception as e:
        # Clear before sleeping to let other threads try
        login_attempts.clear()

        # Use exponential backoff with jitter for retrying, capping at 30 seconds
        wait_time = min(3 * (2 ** retry) + round(random.random(), 3),30) 
        logger.warning(f'Failed to get access_token from fpt-sms. Retrying in {wait_time} seconds ...')
        time.sleep(wait_time)
    
    # Try again with incremented retry counter if we haven't reached the max
    if retry < MAX_RETRIES - 1:
        return login_to_fpt(retry=retry+1)
    return None


def cal_fpt_sms_api(api_path, body, retry=0):
    global _fpt_token

    headers = {"Authorization": f'Bearer {get_fpt_token()}'}
    url = f'{settings.SMS_SERVICE_URL}/{api_path}'
    logger.info(f'POST {url}: {body}')
    response = requests.post(url, headers=headers, json=body)

    if response.status_code == 401:
        logger.warning(f'Unauthorized access to fpt-sms service. Token may have expired. Retrying with new token request ...')
        _fpt_token = None
        if retry < MAX_RETRIES - 1:
            return cal_fpt_sms_api(api_path, body, retry=retry + 1)
        else:
            logger.error(f'Failed after {MAX_RETRIES} attempts on POST {url}: {body} ')
            return response
    elif response.status_code == 429:        
        if retry < MAX_RETRIES - 1:
            retry_after = int(response.headers.get('retry-after', 1)) + round(random.random(), 3)
            logger.warning(f'Too many requests to fpt-sms service. Retrying in {retry_after} seconds ...')
            time.sleep(retry_after)
            return cal_fpt_sms_api(api_path, body, retry=retry + 1)
        else:
            logger.error(f'Failed after {MAX_RETRIES} attempts on POST {url}: {body} ')
            return response
    return response


@pf.run_async_in_thread
def send_to_fpt(name, email, voucher_list, phone, membership, payment_method):
    # For online payment success -> payment_status = 1 (no action anymore)
    for voucher in voucher_list:
        fpt_api_url = 'api/v1/orders/create-order'
        body = {"phone": phone, "payment_method": payment_method, "email": email, "name": name, "payment_status": 1,
                "delivery_status_code": 0, "product_code": membership, "voucher_code": voucher}
        try:
            response = cal_fpt_sms_api(fpt_api_url, body)
        except Exception as e:
            logging.exception(f'send_to_fpt({name}, {email}, {voucher_list}, {phone}, {membership}, {payment_method})')


def send_to_fpt_cod(name, email, phone, membership, deal_id, stage, shipment_object=None):
    # For COD (continue to handle on sms server)
    fpt_api_url = 'api/v1/orders/create-order'
    body = {"phone": phone, "payment_method": 'COD', "email": email, "name": name, "payment_status": 0,
            "delivery_status_code": 0, "product_code": membership, "deal_id": deal_id, "stage": stage}
    order_id = None
    try:
        response = cal_fpt_sms_api(fpt_api_url, body)
        logger.info(f'send_to_fpt_cod: body {body} and status {response.status_code} {response.text}')
        if response.json()['data'] is not None:
            order_id = response.json()['data']['id']
            if shipment_object:
                t = shipment_object
            else:
                # TODO: optimize using update and affected records
                t = Shipment.objects.get(dhl_id="VNBWA" + deal_id)
            if not t.fpt_sms_order_id:
                # bundle of packages -> one shipment id - multiple sms_id (the first is enough)
                t.fpt_sms_order_id = order_id
                t.save()
    except Shipment.DoesNotExist:
        logger.warning(f'send_to_fpt_cod: dhl_id VNBWA{deal_id} not in Shipment table')
    except json.decoder.JSONDecodeError:
        logger.warning('send_to_fpt_cod: response can not be serialize, input may be invalidated')
    except Exception as e:
        logger.exception('send_to_fpt_cod')
    return order_id


def update_sms_delivery_status(crm_id, delivery_status, delivery_status_sms_code):
    if delivery_status_sms_code not in ('out_for_delivery', 'delivering'):
        return 0
    try:
        # TODO: optimize using update and affected records
        t = Shipment.objects.get(dhl_id="VNBWA" + crm_id)
        order_id = t.fpt_sms_order_id
        logger.info(f'update_sms_delivery_status: crm_id {crm_id} - sms_order_id {order_id}')
        if order_id and delivery_status_sms_code != t.delivery_message:
            status_code = update_sms_delivery_status_api(order_id, delivery_status, delivery_status_sms_code)
            if status_code == 200:
                t.delivery_status = delivery_status
                t.delivery_message = delivery_status_sms_code
                t.save()
            return 1
    except Shipment.DoesNotExist:
        logger.warning(f'update_sms_delivery_status: dhl_id VNBWA{crm_id} not in Shipment table')
    except Exception as e:
        logger.exception('update_sms_delivery_status')
    return 0


def update_sms_delivery_status_api(order_id, delivery_status, delivery_status_sms_code):
    try:
        fpt_api_url = f'api/v1/orders/{order_id}/update-delivery-status'
        body = {"delivery_status": delivery_status_sms_code}
        response = cal_fpt_sms_api(fpt_api_url, body)
        logger.info(f'update_sms_delivery_status: {response.status_code}')
        return response.status_code
    except Exception as e:
        logger.exception('update_sms_delivery_status')
    return 0


def update_sms_payment_status_api(order_id, payment_status):
    try:
        fpt_api_url = f'api/v1/orders/{order_id}/update-payment-status'
        body = {"payment_status": payment_status}
        response = cal_fpt_sms_api(fpt_api_url, body)
        logger.info(f'update_sms_payment_status: {order_id} {body} {response.status_code} {response.text}')
        return response.status_code
    except Exception as e:
        logger.exception('update_sms_payment_status')
    return 0


class FPT:
    @staticmethod
    def send_sms(phone, message):
        fpt_api_url = 'api/v1/orders/send-sms'
        body = {"phone": phone, "message": message}
        try:
            response = cal_fpt_sms_api(fpt_api_url, body)
            return response
        except Exception as e:
            logging.exception('send_sms')


if __name__ == "__main__":
    # FPT_LOGIN_URL = 'http://sms.elsanow.co' + '/api/v1/login'
    # body = {"email": '', "password": ''}
    # response = requests.post(FPT_LOGIN_URL, json=body)
    # res = response.json()
    # if res['status'] == 'success':
    #     token = res['data']['token']
    #     print(token)
    def test_token_fail():
        _fpt_api_url = 'http://sms.elsanow.co/api/v1/orders/41575/update-delivery-status'
        _body = {"delivery_status": 'test'}
        _headers = {"Authorization": 'Bearer %s' % 'token'}
        _response = requests.post(_fpt_api_url, headers=_headers, json=_body)
        assert _response.status_code == 401

    test_token_fail()
