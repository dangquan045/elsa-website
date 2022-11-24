import json
import logging

import requests

from api.models import ExternalVoucherTracking
from elsawebsite import settings
from helper.profile import create_retry_decorator

logger = logging.getLogger(__name__)


class GotItAPI:
    @staticmethod
    def check_voucher(voucher):
        payload = {
            "pin": settings.GOTIT_PIN,
            "code": voucher,
        }
        data = {
            "voucher": voucher,
            "amount": 0,
            "currency": "vnd",
            "valid": False,
        }
        try:
            """
            {
                "valid": true,
                "state": 5,
                "message": "Active",
                "message_vi": "Voucher hợp lệ",
                "used_store": [],
                "usedDate": "",
                "expiryDate": "2022-12-21",
                "cancelDate": "",
                "products": {
                    "product_name_vi": "Quà tặng Got It (new) - 20.000VND",
                    "product_name_en": "Got It eGift (new) - 20.000VND",
                    "type": "c",
                    "value": 20000,
                    "poscode": "",
                    "sku": ""
                },
                "bill_number": ""
            }
            """
            response = requests.post(settings.GOTIT_API + "/check.json", json=payload)
            if response.status_code == 200:
                obj = response.json()
                if obj["valid"]:
                    data["valid"] = obj["valid"]
                    data["amount"] = int(obj["products"]["value"])
                else:
                    logger.warning(f"Got It check voucher err: {obj['message']}")
            elif response.status_code == 500:
                message = response.json()["message"]
                logger.warning(f"Got It check voucher err: {response.status_code} {message} {payload}")
            else:
                logger.warning(f"Got It check voucher err: {response.status_code} {response.text} {payload}")
        except:
            logger.warning(f"Got It check voucher err {payload}")
        return data

    # @staticmethod
    # def mark_used_vouchers(vouchers, bill_number, total_bill):
    #     payload = {
    #         "pin": settings.GOTIT_PIN,
    #         "code": vouchers,
    #         "bill_number": bill_number,
    #         "total_bill": total_bill,
    #     }
    #     data = {
    #         "code": vouchers,
    #         "amount": 0,
    #     }
    #     try:
    #         response = requests.post(settings.GOTIT_API + "/usemultiple.json", json=payload)
    #         logger.info(f"Got It use multiple voucher: {response.status_code} {response.text}")
    #         if response.status_code == 200:
    #             json = response.json()
    #             if not json["success"]:
    #                 """
    #                 {
    #                     "success": false,
    #                     "message": "Used Before",
    #                     "message_vi": "Voucher không hợp lệ. Đã sử dụng.",
    #                     "code": "4522041126",
    #                     "bill_number": "A001232345"
    #                 }
    #                 """
    #                 logger.exception(f"Got It use multiple voucher not success: {response.text}")
    #                 if "code" in json:
    #                     vouchers.remove(json["code"])
    #                     # TODO: update voucher table mark used
    #                     return GotItAPI.mark_used_vouchers(vouchers, bill_number, total_bill)
    #             elif "products" in json:
    #                 data["code"] = json["code"]
    #                 for product in json["products"]:
    #                     data["amount"] += product["value"]
    #     except:
    #         logger.exception(f"Got It use multiple voucher err")
    #     return data

    @staticmethod
    def gotit_mark_used_voucher(voucher, bill_number, total_bill):
        return gotit_mark_used_voucher(voucher, bill_number, total_bill)


class GotItException(ValueError):
    pass


def cond(e, times):
    if times >= 1:
        return False
    if not isinstance(e, GotItException):
        return False
    logger.warning('Exception on Got It, retrying')
    return True


def last_exception_handler(func_name, except_str, *args, **kwargs):
    logger.warning('Got It exception, saving the case to database')
    ExternalVoucherTracking.new(function=func_name, args_dumped=json.dumps(args), kwarg_dumped=json.dumps(kwargs), provider='gotit', reason=except_str)


_retry = create_retry_decorator(cond, waiting_time=5, raise_ex=True, last_exception_handler=last_exception_handler)


@_retry
def gotit_mark_used_voucher(voucher, bill_number, total_bill):
    payload = {
        "pin": settings.GOTIT_PIN,
        "code": voucher,
        "bill_number": bill_number,
        # "total_bill": total_bill,
    }
    _total_bill = int(total_bill)
    if _total_bill > 1000:
        payload["total_bill"] = _total_bill
    err = None
    try:
        response = requests.post(settings.GOTIT_API + "/use.json", json=payload)
        print(f'gotit_mark_used_voucher {response.status_code} {response.text}')
        if response.status_code == 200:
            obj = response.json()
            if not obj["success"]:
                """
                {
                    "success": false,
                    "state": 4,
                    "message": "Used Before",
                    "message_vi": "Voucher không hợp lệ. Đã sử dụng.",
                    "used_store": {
                        "name_vi": "Got It",
                        "name_en": "Got It"
                    },
                    "usedDate": "2022-02-24 16:23:16",
                    "expiryDate": "2022-12-21",
                    "cancelDate": "",
                    "products": {
                        "product_name_vi": "Quà tặng Got It (new) - 20.000VND",
                        "product_name_en": "Got It eGift (new) - 20.000VND",
                        "type": "c",
                        "value": 20000,
                        "poscode": "",
                        "sku": ""
                    },
                    "bill_number": "A001232345"
                }
                {
                    "success": false,
                    "message": "Voucher Code not right",
                    "message_vi": "Mã voucher không đúng",
                    "error": "Error Code: 0123456789"
                }
                """
                err = obj["message"] or f'{response.text}'
        else:
            err = f'{response.text}'
    except Exception as e:
        raise GotItException(f'{str(e)}')

    if err is not None:
        raise GotItException(f'{err}')
