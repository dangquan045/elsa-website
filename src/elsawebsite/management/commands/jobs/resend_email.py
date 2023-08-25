import csv
import os
import time
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api.models import SuccessPayment
from elsawebsite.discount_plan import ORDER_DESCRIPTION
from elsawebsite.payment.local_payment import XenditNotify
from elsawebsite.payment.paypal_payment import PayPal
from elsawebsite.payment.vietnam_payment import BasePaymentMultiVN
from elsawebsite.utils.voucher_util import product_code_to_product_type


def get_success_payment_cases(method, start_time, _id=''):
    _start_time = timezone.datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
    # or datetime.datetime(2023, 8, 22, 11, 0)
    if _id:
        rows = SuccessPayment.objects.filter(id=_id)
    else:
        rows = SuccessPayment.objects.filter(method=method, created__gt=_start_time)
    x = BasePaymentMultiVN()
    y = PayPal()
    z = XenditNotify()
    lang_map = {
        'TH': 'th',
        'ID': 'id'
    }
    for row in rows:
        time.sleep(1)
        customer_email = row.user_info.get('email')
        customer_name = row.user_info.get('name')
        customer_country = row.user_info.get('country')
        discount_code = row.discount_info.get('discount_code')
        # currency = row.discount_info.get('currency')
        voucher_list = row.discount_info.get('voucher')
        membership = row.discount_info.get('membership')
        memberships = x.break_memberships(membership)
        external_codes = row.discount_info.get('external_codes', {})
        lang = lang_map.get(customer_country, 'en')

        if method == 'paypal':
            y.send_email(customer_name, customer_email, voucher_list, discount_code, customer_country,
                        is_auto_redeem=False)
        elif method == 'xendit':
            z.send_email(customer_name, customer_email, voucher_list, discount_code, 'ID')
        else:
            x.send_email(customer_name, customer_email, voucher_list,
                         discount_code, customer_country,
                         membership=membership,
                         **external_codes,
                         package_name=ORDER_DESCRIPTION.get(lang, {}).get(membership, membership),
                         product_types=[product_code_to_product_type(name, None) for name in memberships])

class Command(BaseCommand):
    help = 'resend email'

    def add_arguments(self, parser):
        pass

    def resend_email(self):
        pass

    def handle(self, *args, **options):
        # write code here
        method_th = '2cp2'
        method_id = 'id2cp2'
        PAYOO_METHOD = 'payoo'
        MOMO_METHOD = 'momo'
        BOTCAKE_MOMO_METHOD = 'botcake_momo'
        MOMO_POSTPAID_METHOD = 'postpaid_momo'
        SHOPEE_METHOD = 'shopee'
        XENDIT_METHOD = 'xendit'
        PAYPAL_METHOD = 'paypal'
        start_time = '2023-08-22 11:00:00'
        # method_paypal = 'paypal'
        get_success_payment_cases(method_th, start_time)
        get_success_payment_cases(method_id, start_time)
        _id = 149703
        get_success_payment_cases(method_th, start_time, _id=_id)
        pass
