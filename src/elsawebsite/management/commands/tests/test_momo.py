import json

from django.core.management.base import BaseCommand
import unittest


# Write your test case here
# from api.views import CheckMomo
from elsawebsite.utils.payment_check import check_momo_order, check_payoo_order


class Test(unittest.TestCase):
    def test_momo(self):
        # 'orderId=GJX6RPE16&requestId=1640937963817id'
        # print(CheckMomo().get_momo_data('3360854000163609864'))
        # print(check_momo_order('3360854000191441011_momo_9f0b', 'b25lX3llYXJfY3JlZGl0X18wNzgyMjc1MjAxX19sZXRyYW50b3V5ZW4xMTJAZ21haWwuY29tX19WTlRFTF9fTUVJQ0hBTl9fTEVBRF9fCEzDqiBUcuG6p24gVOG7kSBVecOqbl9fTFAyNA=='))
        # print(json.loads(check_payoo_order('3360854000199584568_payoo_5004', '20220523')[1]['ResponseData']))
        # self.assertEqual('dummy', 'dummy')
        print(check_momo_order('3360854000238435031_momo_58df'))


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
