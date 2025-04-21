from datetime import datetime, timedelta
import random
import time

import requests
import json
import logging
from django.conf import settings
from dhl.models import Shipment
from elsawebsite.utils import email
from helper import profile as pf
logger = logging.getLogger(__name__)

__all__ = ['send_to_fpt', 'send_to_fpt_cod', 'FPT']
_next_login_time = (datetime.now() + timedelta(seconds=3000)).strftime('%Y%m%d-%H:%M:%S')


def get_token(retry=0):
    global _next_login_time
    fpt_login_url = settings.SMS_SERVICE_URL + '/api/v1/login'
    body = {"email": settings.SMS_SERVER_EMAIL, "password": settings.SMS_SERVER_PASSWORD}
    try:
        response = requests.post(fpt_login_url, json=body)
        logger.info(f'sms server response status {response.status_code}')
        logger.info(f'{fpt_login_url} {response.headers} {response.text}')
        if response.status_code == 429:  # know how long to wait
            logger.warning(f'Too many login to sms server {response.headers}, could be lockout')
            if retry < 3:
                retry_after = int(response.headers.get('retry-after', 1)) + round(random.random(), 3)
                logger.info(f'Retry login sms server after {retry_after} seconds')
                time.sleep(retry_after)  # sleep for headers['Retry-After']
                return get_token(retry=retry + 1)
        res = response.json()
        if res['status'] == 'success':
            token = res['data']['token']
            try:
                _expire = max(int(res['data'].get('expires_in', 3600)) - 600, 10)
                _next_login_time = (datetime.now() + timedelta(seconds=_expire)).strftime('%Y%m%d-%H:%M:%S')
            except:
                pass
            return token
        else:
            raise ValueError('Can not login to sms server')
    except json.decoder.JSONDecodeError as jde:
        logger.warning('login to sms server fail, response can not be serialize')
        raise jde
    except Exception as e:
        logger.exception('login to sms server')
        raise e


login_attempts = []


def login_to_fpt(retry=0):
    global login_attempts
    if len(login_attempts) > 0:
        while len(login_attempts) > 0:
            logger.info('waiting for loging in sms server')
            time.sleep(1 + round(random.random(), 3))
        logger.info('finish waiting for loging in sms server')
        return _fpt_token

    login_attempts.append(1)
    logger.info('attempt login to sms server')
    try:
        return "get_token"#()
    except Exception:
        # Retry until success, don't know how long to wait
        logger.warning('login to sms server fail, retrying')
        if retry == 3:
            # email.send_mail(settings.ADMIN_MAILS, 'Urgent! login to sms server fail', f'number of retry: {retry}',
            #                 bcc_to_admins=False)
            logger.exception('login to sms server fail, number of retry: %s', retry)
        time.sleep(3 + round(random.random(), 3))
        login_attempts.clear()
        # return login_to_fpt(retry=retry+1)
    finally:
        login_attempts.clear()
        logger.info('login sms server finish')

if settings.ELSA_STAGE != 'development':
    _fpt_token = login_to_fpt()


def cal_fpt_sms_api(api_path, body, retry=0):
    global _fpt_token
    if _next_login_time < datetime.now().strftime('%Y%m%d-%H:%M:%S'):
        _fpt_token = login_to_fpt()
    headers = {"Authorization": 'Bearer %s' % _fpt_token}
    url = f'{settings.SMS_SERVICE_URL}/{api_path}'
    response = requests.post(url, headers=headers, json=body)
    if response.status_code == 401:
        _fpt_token = login_to_fpt()
        if retry < 3:
            return cal_fpt_sms_api(api_path, body, retry=retry + 1)
        else:
            logger.warning('Retry sms server api unsuccessful')
    elif response.status_code == 429:
        logger.warning(f'Too many requests to sms server {response.headers}')
        if retry < 3:
            retry_after = int(response.headers.get('retry-after', 1)) + round(random.random(), 3)
            logger.info(f'Retry sms server api after {retry_after} seconds')
            time.sleep(retry_after)  # sleep for headers['Retry-After']
            return cal_fpt_sms_api(api_path, body, retry=retry + 1)
        else:
            logger.warning('Retry sms server api unsuccessful')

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
