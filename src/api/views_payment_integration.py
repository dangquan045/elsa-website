import base64
import hashlib
import hmac
import json
import logging
import time

import requests
from django.http import HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View

from api.views import CheckMomo
from elsawebsite import settings
from elsawebsite.baseviews import BasePaymentViewVN
from elsawebsite.utils.payment_check import check_momo_order
from elsawebsite.utils.throttling import real_ip

logger = logging.getLogger(__name__)


def signature(message, secret):
    signed = hmac.new(secret, message.encode(), hashlib.sha256).hexdigest()
    return signed


class BotCakeMomo(BasePaymentViewVN):
    _country_code = 'VN'
    _method = 'botcake_momo'
    _default_currency = 'vnd'

    def post(self, request):
        secret = request.META.get('HTTP_X_BI_AUTH')
        if secret != settings.BI_AUTH_KEY:
            return HttpResponse('Permission denied!', status=403)
        customer_name = request.POST.get('name')
        phone = request.POST.get('phone')
        customer_email = request.POST.get('email')
        crm_id = request.POST.get('crm_id')
        data_type = request.POST.get('crm_type', 'DEAL')
        order_id = request.POST.get('order_id')
        request_id = request.POST.get('request_id')
        discount_code = request.POST.get('discount_code')
        price_reducing_code = request.POST.get('price_reducing_code')
        lead_source = request.POST.get('lead_source')
        membership = request.POST.get('membership')
        vnd_amount = request.POST.get('amount')

        check = check_momo_order(order_id, request_id)
        if not check or check[1]['resultCode'] != 0:
            return HttpResponse('Payment failed!', status=400)
        if settings.MOMO_PARTNER_CODE and check[1]['partnerCode'] != settings.MOMO_PARTNER_CODE:
            return HttpResponse('Permission denied!', status=400)

        order_no = f'botcake_momo_{order_id}'
        try:
            # TODO: security: using crm_id/order_id? - or get voucher from CRM?
            # usig  order_id -> user can reuse momo id from elsa portal
            # using crm_id -> user can reuse order_id and change crm_id
            voucher_created = self.check_voucher_created(order_id)
            # voucher_list = self.get_voucher_list(order_no)
        except:
            logger.exception("/botcake momo: check_voucher_created {}".format(order_no))
            voucher_created = False
            # voucher_list = False

        if not voucher_created:
            quantity = 1
            device = ''
            method = self._method
            currency = self._default_currency
            payment_info = {
                'data': request.POST.dict()
            }
            voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                                customer_email, phone,
                                                lead_source, discount_code, price_reducing_code, membership,
                                                quantity,
                                                vnd_amount, currency.lower(),
                                                device, method, payment_info)
            return HttpResponse(json.dumps({"status": 'success'}), status=200)
        else:
            return HttpResponse(json.dumps({"status": 'created'}), status=201)

