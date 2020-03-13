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
        request = {'amt': '38.56', 'cc': 'USD', 'cm': '640613f1c6edcf6b4958bd1a70e00496ca8ddb7db7048530e33d9026d251e02d', 'item_name': 'one_year_credit', 'item_number': 'PAYPAL_3360854000060439233', 'st': 'Completed', 'tx': '95J38956AC4863945'}
        tx = request.get('tx')
        amt = two_decimal_number(request.get('amt'))
        order_no = request.get('item_number')
        membership = request.get('item_name')
        status = request.get('st')
        currency = request.get('cc').lower()

        signature = request.get('cm')
        check_signature = payment_portal.PayPalTweak.sign(f'{amt}_{order_no}_{membership}_{currency}')
        print(signature, check_signature)
        #     640613f1c6edcf6b4958bd1a70e00496ca8ddb7db7048530e33d9026d251e02d
        # ['one_year_credit', '+17703661998', 'ngocdiembt@yahoo.com', 'TELVI', 'PAYOO50', 'LEAD', 'Le ngoc diem']
        session = payment_portal.PayPalTweak.combine_info(membership, '+17703661998', 'ngocdiembt@yahoo.com',
                                                          'TELVI', '', 'LEAD',
                                                          'Le ngoc diem', str(amt), 'usd')
        print(session)
        # b25lX3llYXJfY3JlZGl0X18rMTc3MDM2NjE5OThfX25nb2NkaWVtYnRAeWFob28uY29tX19URUxWSV9fX19MRUFEX19MZSBuZ29jIGRpZW1fXzM4LjU2X191c2Q=

    def handle(self, *args, **options):
        tx = '18M26798VM634284E'
        print(self.get_paypal_data(tx))
        # print(self.check_signature())
