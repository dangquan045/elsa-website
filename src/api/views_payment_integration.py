import hashlib
import hmac
import json
import logging
from django.http import HttpResponse

from elsawebsite import settings
from elsawebsite.payment.vietnam_payment import BasePaymentViewVN
from elsawebsite.utils.payment_check import check_momo_order

logger = logging.getLogger(__name__)


def signature(message, secret):
    signed = hmac.new(secret, message.encode(), hashlib.sha256).hexdigest()
    return signed


class BotCakeMomo(BasePaymentViewVN):
    # do not support multi package -> only inherit BasePaymentViewVN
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
        quantity = 1
        device = ''
        method = self._method
        currency = self._default_currency
        payment_info = {
            'data': request.POST.dict()
        }
        # No price_reducing_code  to recalculate packages price -> only support 1 package
        if not self.validate_membership(membership):
            if membership.start_withs('1 x '):
                membership = membership[4:]
                if not self.validate_membership(membership):
                    logger.warning(f'Unsupported membership {request.POST.dict()}!')
                    return HttpResponse(f'Unsupported membership {membership}!', status=400)
            else:
                logger.warning(f'Unsupported membership {request.POST.dict()}!')
                return HttpResponse(f'Unsupported membership {membership}!', status=400)
        voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                            customer_email, phone,
                                            lead_source, discount_code, price_reducing_code, membership,
                                            quantity,
                                            vnd_amount, currency.lower(),
                                            device, method, payment_info)
        return HttpResponse(json.dumps({"status": 'success'}), status=200)


