import requests
from django.conf import settings
from django.core.management.base import BaseCommand
import unittest
import jwt

# Write your test case here
from elsawebsite.utils.payment_portal import jwt_encode


class Test(unittest.TestCase):
    def test_dummy(self):
        self.assertEqual('dummy', 'dummy')

    def test_jwt_encode(self):
        header = {
            "typ": "JWT",
            "alg": "HS256"
        }
        payload = {
            "merchantID": settings.MY2P2C_VIETNAM_MERCHANT_ID,
            "invoiceNo": "1523953661",
            "description": "item 1",
            "amount": 1000.00,
            "currencyCode": "SGD"
        }

        secret = "ECC4E54DBA738857B84A7EBC6B5DC7187B8DA68750E88AB53AAA41F548D6F2D9"

        output = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJtZXJjaGFudElEIjoiSlQwMSIsImludm9pY2VObyI6IjE1MjM5NTM2NjEiLCJkZXNjcmlwdGlvbiI6Iml0ZW0gMSIsImFtb3VudCI6MTAwMCwiY3VycmVuY3lDb2RlIjoiU0dEIn0.ElmhOULUdK63FnriSs2XyhH1LxULoTVIopTUuQ77DvA'
        test_output = jwt_encode(secret, header, payload)
        print('\n')
        print(output.split('.')[0])
        print(test_output.split('.')[0])
        encoded_jwt = jwt.encode(payload, secret, algorithm="HS256", headers=header)
        print(encoded_jwt.split('.')[0])
        self.assertEqual(encoded_jwt, test_output)
        jwt_payload = jwt_encode(settings.MY2P2C_VIETNAM_SECRET, header, payload)
        response = requests.post(settings.MY2P2C_ENDPOINT, json={'payload': jwt_payload})
        print(response.text)


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
