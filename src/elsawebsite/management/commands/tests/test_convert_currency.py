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

    def handle(self, *args, **options):
        from elsawebsite.baseviews import BasePaymentView
        _ = BasePaymentView()
        x = _.convert_to_usd(895000, 'vnd')
        print(x)
        print(_.convert_to_usd(x, 'usd'))
        print(_.convert_usd_to_vnd(x))
        print(_.convert_to_usd(1599, 'thb'))
        print(_.convert_to_usd(12300, 'jpy'))
