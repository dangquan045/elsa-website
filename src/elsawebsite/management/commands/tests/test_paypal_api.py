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

    def get_paypal_data(self, tx):
        if settings.ENVIRON == 'PROD':
            url = settings.PAYPAL_URL
            identity_token = settings.PAYPAL_IDENTITY_TOKEN
        else:
            url = settings.SANDBOX_PAYPAL_URL
            identity_token = settings.SANDBOX_PAYPAL_IDENTITY_TOKEN
        print(url, identity_token)
        body = {"cmd": "_notify-synch", "tx": tx, "at": identity_token}
        paypal_response = requests.post(url, body)

        fields = paypal_response.text.split('\n')
        transaction_status = fields[0]

        if transaction_status == 'SUCCESS':
            transaction_fields = dict()
            for field in fields[1:(len(fields) - 1)]:
                details = field.split('=')
                transaction_fields[details[0]] = details[1]
            return transaction_fields
        return {}

    def check_signature(self):
        request = {'amt': '38.56', 'cc': 'USD', 'cm': 'ebe330064bda807713a34f7f899305b8114f502b0366668c67b813c46b96b1c5', 'item_name': 'one_year_credit', 'item_number': '3360854000060439233', 'st': 'Completed', 'tx': '95J38956AC4863945'}
        tx = request.get('tx')
        amt = two_decimal_number(request.get('amt'))
        order_no = request.get('item_number')
        membership = request.get('item_name')
        status = request.get('st')
        currency = request.get('cc').lower()

        signature = request.get('cm')
        check_signature = payment_portal.PayPalTweak.sign(f'{amt}_{order_no}_{membership}_{currency}')
        print(signature, check_signature)

    def handle(self, *args, **options):
        tx = '95J38956AC4863945'
        print(self.get_paypal_data(tx))
        print(self.check_signature())

