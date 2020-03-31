import logging
import time

from django.core.management.base import BaseCommand, CommandError

from elsawebsite.baseviews import BaseView, BasePaymentView
from elsawebsite.utils import PayooTweak, voucher_util
import csv

class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        result = []
        discount_code = 'LAZVI013M99'
        quantity = 800
        discount_percent = 99.65
        amt = 0.04

        # d = timezone.now() + datetime.timedelta(days=2)
        # expire_at = d.strftime('%Y%m%d')
        voucher_dict = voucher_util.gen_voucher_list('three_months_credit', quantity, discount_percent, discount_code, amt,
                                                     expire_at='20200304', is_new=True)
        result = BasePaymentView.list_from_dict(voucher_dict, False)
        try:
            with open('eggs.csv', 'w', newline='') as csvfile:
                spamwriter = csv.writer(csvfile, delimiter=' ',
                                        quotechar='|', quoting=csv.QUOTE_MINIMAL)
                for v in result:
                    spamwriter.writerow([v])
        except Exception as e:
            print(str(e))
        print(result)
