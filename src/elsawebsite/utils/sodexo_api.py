import json
import logging
import time

import requests

from api.models import ExternalVoucherTracking
from elsawebsite import settings
from helper.profile import create_retry_decorator

logger = logging.getLogger(__name__)


class SodexoAPI:
    @staticmethod
    def get_headers(bill_number):
        return {
            'Content-Type': 'application/json',
            'Authorization': settings.SODEXO_AUTH_KEY,
            'Merchant-Id': settings.SODEXO_AUTH_ID,
            'Branch-Id': '1',
            'Pos-Id': bill_number,
            'Pos-Transaction-No': bill_number,
            'Pos-Transaction-DateTime': str(round(time.time() * 1000)),  # UTC milliseconds
        }

    @staticmethod
    def check_vouchers(vouchers, bill_number):
        """
        :param vouchers: ['voucher1', 'voucher2', 'voucher3']
        :param bill_number
        :returns: check if voucher is using by an user -> if not, call provider API
        {
            'provider': 'sodexo',
            'vouchers': [
                {
                    'voucher': 'voucher1',
                    'amount': 0,
                    'currency': 'vnd',
                    'valid': True  # not using, not used
                }
            ],
            'total_amount': 0,
            'valid_vouchers_str': 'voucher1,voucher2'
        }
        """
        new_headers = SodexoAPI.get_headers(bill_number)
        json_data = json.dumps(vouchers)
        data = {
            'provider': 'sodexo',
            'vouchers': [],
            'total_amount': 0,
            'valid_vouchers_str': ''
        }
        try:
            """
            {
                "areAllVouchersValid": false,
                "vouchers": [
                    {
                        "code": "7982193042",
                        "isValid": true,
                        "faceValue": 100000
                    },
                    {
                        "code": "1234567890",
                        "isValid": false
                    }
                ],
                "totalFaceValue": 100000,
                "validVoucherResult": [
                    {
                        "code": "7982193042",
                        "tags": []
                    }
                ],
                "invalidVoucherResult": [],
                "invalidVoucherCodes": [
                    "1234567890"
                ],
                "validVoucherCodes": [
                    "7982193042"
                ]
            }
            """
            response = requests.post(settings.SODEXO_API + "/voucher/validate", data=json_data, headers=new_headers)
            print(f"Sodexo check voucher err: status_code={response.status_code} text={response.text} json={json_data} headers={new_headers}")
            if response.status_code == 200:
                obj = response.json()
                data['total_amount'] = obj['totalFaceValue']
                data['valid_vouchers_str'] = ",".join(obj['validVoucherCodes'])
                for voucher in obj['vouchers']:
                    data['vouchers'].append({
                        'voucher': voucher.get('code'),
                        'amount': voucher.get('faceValue', 0),
                        'currency': 'vnd',
                        'valid': voucher.get('isValid', False)
                    })
            else:
                logger.warning(f"Sodexo check voucher err: {response.status_code} {response.text} {vouchers}")
        except Exception as e:
            print(str(e))
            logger.warning(f"Sodexo check voucher err {vouchers}", str(e))
        return data


class SodexoException(ValueError):
    pass


def cond(e, times):
    if times >= 1:
        return False
    if not isinstance(e, SodexoException):
        return False
    logger.warning('Exception on Sodexo, retrying')
    return True


def last_exception_handler(func_name, except_str, *args, **kwargs):
    logger.warning('Sodexo exception, saving the case to database')
    ExternalVoucherTracking.new(function=func_name,
                                args_dumped=json.dumps(args),
                                kwarg_dumped=json.dumps(kwargs),
                                provider='Sodexo',
                                reason=except_str)


_retry = create_retry_decorator(cond, waiting_time=5, raise_ex=True, last_exception_handler=last_exception_handler)


@_retry
def sodexo_mark_used_vouchers(vouchers, bill_number):
    headers = SodexoAPI.get_headers(bill_number)
    err = None
    try:
        """
        {
            "isRedeemed": true,
            "vouchersRedeemed": [
                "7982193042"
            ],
            "redeemedVouchersWithTag": [
                {
                    "code": "7982193042",
                    "tags": []
                }
            ],
            "transactionId": "306A4634-C913-42B3-964F-F95635CB2998",
            "transactionValue": "100000",
            "message": "All vouchers successfully redeemed"
        }
        """
        response = requests.post(settings.SODEXO_API + "/voucher/redeem", json=vouchers, headers=headers)
        logger.info(f"Sodexo use multiple voucher: {response.status_code} {response.text}")
        if response.status_code == 200:
            err = None
        elif response.status_code in [406, 401, 400]:
            obj = response.json()
            """
            # Response Status 406 Not Acceptable
            {
                "isRedeemed": false,
                "transactionValue": "0",
                "message": "Invalid/Duplicate vouchers supplied",
                "invalidVouchers": [
                    "1234567890"
                ]
            }
            # Response Status 401
            {
              "message": "Unauthorized"
            }
            # Response Status 400
            {
              "message": "Bad Request"
            }
            """
            err = obj.get('message', f'{response.text}')
        else:
            err = f'{response.text}'
    except Exception as e:
        raise SodexoException(f'{str(e)}')

    if err is not None:
        raise SodexoException(f'{err}')
