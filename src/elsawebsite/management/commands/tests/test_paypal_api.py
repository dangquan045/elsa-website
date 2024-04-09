import json

import requests
from django.conf import settings

import logging

from django.core.management.base import BaseCommand, CommandError

from api.models import PaypalPayment
from elsawebsite.payment.paypal_payment import NewPayPal, PaypalNotify
from elsawebsite.utils import payment_portal, voucher_util
from elsawebsite.utils.currency_format import two_decimal_number


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def get_paypal_data(self, tx, x={}):
        url = settings.PAYPAL_URL
        url = 'https://ipnpb.paypal.com/cgi-bin/webscr'
        identity_token = settings.PAYPAL_IDENTITY_TOKEN
        print(url, identity_token)
        body = {"cmd": "_notify-validate", **x}
        paypal_response = requests.post(url, body)
        print(paypal_response.status_code)
        # 403 - Forbidden + html
        # 200 FAIL Error: 4003
        print(paypal_response.text)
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

    def test(self, *args, **options):
        tx = '4R9645312E612140F'
        paypal_data = self.get_paypal_data(tx)
        _1, _2 = NewPayPal().get_paypal_data(tx)
        assert json.dumps(paypal_data) == json.dumps(_2)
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

    def test_matching(self):
        data = {'mc_gross': '164.43', 'settle_amount': '26.55', 'protection_eligibility': 'Eligible', 'address_status': 'confirmed', 'payer_id': 'CXRNQUZVJGB8N', 'tax': '0.00', 'address_street': 'Rua+Trujilo+40+202%0D%0AJardim+Lind%C3%B3ia', 'payment_date': '14%3A14%3A55+Mar+07%2C+2021+PST', 'payment_status': 'Completed', 'charset': 'UTF-8', 'address_zip': '91050-360', 'first_name': 'Juliana', 'mc_fee': '7.83', 'address_country_code': 'BR', 'exchange_rate': '0.169541', 'address_name': 'Juliana+Strelow', 'settle_currency': 'USD', 'custom': '0a2b9cd0e7b7f493c03d4947045832beb1b7cc44660d86df5516faaf8806fdc0', 'payer_status': 'unverified', 'business': 'payment%40elsanow.io', 'address_country': 'Brazil', 'address_city': 'Porto+Alegre', 'quantity': '1', 'payer_email': 'ju_strelow%40hotmail.com', 'txn_id': '2RD11712HY315940G', 'payment_type': 'instant', 'last_name': 'Strelow', 'address_state': 'RS', 'receiver_email': 'payment%40elsanow.io', 'payment_fee': '', 'shipping_discount': '0.00', 'insurance_amount': '0.00', 'receiver_id': 'WM3SE49UXNE64', 'txn_type': 'web_accept', 'item_name': 'one_year_credit', 'discount': '0.00', 'mc_currency': 'BRL', 'item_number': 'INFENGLISHBR-ELSASPEAK-PAYPAL_NONZOHO-e86f031c-2072-4d3a-8ff5-316e29b59e29_paypal_40f9', 'residence_country': 'BR', 'shipping_method': 'Default', 'handling_amount': '0.00', 'transaction_subject': '', 'payment_gross': '', 'shipping': '0.00'}
        return PaypalNotify().handle(data)

    def test_check_membership(self):
        discount_code = 'INFENGLISHBR'
        currency = 'brl'
        amt = '234.89'
        membership = 'lifetime_membership'
        print(NewPayPal().check_price(discount_code, currency, amt, membership))

    def new_api(self, tx):
        x = 'https://api-m.paypal.com/v1/reporting/transactions'
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {settings.PAYPAL_IDENTITY_TOKEN}"}
        res = requests.get(x, params={'transaction_id': tx, 'fields': 'all', 'page_size':100, 'page': 1}, headers=headers)
        return res.text

    def handle(self, *args, **options):
        # self.test(*args, **options)
        # print(self.test_matching())
        # self.test_check_membership()
        x = dict(mc_gross = '12399',
protection_eligibility = 'Eligible',
payer_id = 'Q5DYVEZAV89HY',
payment_date = '19:49:53 Aug 02, 2023 PDT',
payment_status = 'Completed',
charset = 'UTF-8',
first_name = '真実',
mc_fee = '668',
notify_version = '3.9',
custom = 'b68db838b9ad9ed524441f5d8aba43ffd2e99120a9d1787d6104322bebd6c6e9',
payer_status = 'unverified',
business = 'payment@elsanow.io',
quantity = '1',
verify_sign = 'AqNbfNxApeqBr67-zZtoehQil6qvA5zv1Ot8br06Izlm.Rk5PIs.vvH-',
payer_email = 'truth-tree@sky.plala.or.jp',
txn_id = '786845242N2374829',
payment_type = 'instant',
last_name = '木村',
receiver_email = 'payment@elsanow.io',
payment_fee = '',
shipping_discount = '0',
receiver_id = 'WM3SE49UXNE64',
insurance_amount = '0',
txn_type = 'web_accept',
item_name = 'lifetime_membership',
discount = '0',
mc_currency = 'JPY',
item_number = 'WEBJAPRO-ELSASPEAK-PAYPAL_NONZOHO-0ed35f8b-f3b9-431e-819e-0fd13340200a_paypal_8093',
residence_country = 'JP',
shipping_method = 'Default',
transaction_subject = '',
payment_gross = '',
ipn_track_id = 'f504207fed99d')
        print(self.get_paypal_data('5FA70951M2046663F', x))
        # print(self.new_api('5FA70951M2046663F'))
        # rows = PaypalPayment.get_cases()
        # print(rows)
        _1, _2 = NewPayPal().get_paypal_data('5FA70951M2046663F')
        print(_1, _2)
