import requests
from django.conf import settings

import logging

from django.core.management.base import BaseCommand, CommandError

from elsawebsite.utils import payment_portal
from elsawebsite.utils.currency_format import two_decimal_number


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def check_lowprice(self):
        # request = {'amt': '38.56', 'cc': 'USD', 'cm': '640613f1c6edcf6b4958bd1a70e00496ca8ddb7db7048530e33d9026d251e02d', 'item_name': 'one_year_credit', 'item_number': 'PAYPAL_3360854000060439233', 'st': 'Completed', 'tx': '95J38956AC4863945'}
        res = requests.get('http://0.0.0.0:5000/paypal1',params=dict(amt = '2.86',
                                                                    cc = 'USD',
                                                                    item_name = 'one_year_credit',
                                                                    st = 'Completed',
                                                                    tx = '9N808596UG4429314'))
        print(res.text)
    def handle(self, *args, **options):
        self.check_lowprice()
