from django.core.management.base import BaseCommand, CommandError

from elsawebsite.baseviews import BasePaymentViewVN, BasePaymentView


class Command(BaseCommand):
    help = 'Description: this is dummy job'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here to do job, print, debug
        membership = 'lifetime_membership'
        quantity = 1
        discount_percent = 20
        discount_code = 'WEBVIPRO'
        amt = 65.1
        price_reducing_code = 'ELSAVINa954b3af'
        currency = 'usd'
        method = 'momo/payoo'
        BasePaymentViewVN().success_payment('order_no', 'crm_id', '_type', 'customer_name', 'customer_country',
                                            'customer_email', 'phone',
                                            'lead_source', discount_code, price_reducing_code, membership, quantity,
                                            1445000, 'vnd', 'device',
                                            method, {})
        # BasePaymentViewVN().gen_voucher_list(membership, quantity, discount_percent, discount_code, 1445000,
        #                  price_reducing_code=price_reducing_code, method='momo/payoo', lead_source='')
        # BasePaymentView().gen_voucher_list(membership, quantity, discount_percent, discount_code, amt,
        #                  price_reducing_code='DEV', method='momo/payoo', lead_source='')

