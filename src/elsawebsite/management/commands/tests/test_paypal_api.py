import requests
from django.conf import settings

import logging

from django.core.management.base import BaseCommand, CommandError

from elsawebsite.utils import payment_portal, voucher_util
from elsawebsite.utils.currency_format import two_decimal_number


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def get_paypal_data(self, tx):
        url = settings.PAYPAL_URL
        identity_token = settings.PAYPAL_IDENTITY_TOKEN
        print(url, identity_token)
        body = {"cmd": "_notify-synch", "tx": tx, "at": identity_token}
        paypal_response = requests.post(url, body)

        fields = paypal_response.text.split('\n')
        transaction_status = fields[0]
        # fields = ['SUCCESS', 'mc_gross=22.49', 'protection_eligibility=Eligible', 'address_status=confirmed', 'payer_id=S58249CL232TG', 'tax=0.00', 'address_street=Kamenskay', 'payment_date=07%3A05%3A25+Apr+22%2C+2020+PDT', 'payment_status=Completed', 'charset=UTF-8', 'address_zip=69034', 'first_name=sergii', 'mc_fee=1.29', 'address_country_code=UA', 'address_name=sergii+gubin', 'custom=', 'payer_status=unverified', 'business=payment%40elsanow.io', 'address_country=Ukraine', 'address_city=Zaporizhia', 'quantity=1', 'payer_email=sergiigubin%40gmail.com', 'txn_id=9N808596UG4429314', 'payment_type=instant', 'last_name=gubin', 'address_state=ZAPORIZKA+OBL', 'receiver_email=payment%40elsanow.io', 'payment_fee=1.29', 'shipping_discount=0.00', 'insurance_amount=0.00', 'receiver_id=WM3SE49UXNE64', 'txn_type=web_accept', 'item_name=one_year_credit', 'discount=0.00', 'mc_currency=USD', 'item_number=', 'residence_country=UA', 'shipping_method=Default', 'handling_amount=0.00', 'transaction_subject=', 'payment_gross=22.49', 'shipping=0.00', '']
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
        tx = '0FJ59308TG197041E'
        paypal_data = self.get_paypal_data(tx)
        print(paypal_data)
        api = 'https://elsaspeak.com/payment/paypal1'
        cc = paypal_data.get('mc_currency')
        amt = paypal_data["mc_gross"]
        item_name = str(paypal_data.get('item_name', paypal_data.get('item_name1', '')))
        item_number = str(paypal_data.get('item_number', paypal_data.get('item_number1', '')))
        if paypal_data.get("custom"):
            link = f'{api}?amt={amt}&cc={cc}&cm={paypal_data["custom"]}&item_name={item_name}&item_number={item_number}&st=Completed&tx={tx}'
        else:
            link = f'{api}?amt={amt}&cc={cc}&item_name={item_name}&item_number={item_number}&st=Completed&tx={tx}'
        print(link)
        # print(self.check_signature())
        print(voucher_util.check_voucher_created(tx))
