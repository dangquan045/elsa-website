import json

from django.core.management.base import BaseCommand
import unittest


# Write your test case here
from api.views import CheckMomo
from elsawebsite.utils.payment_check import check_momo_order, check_payoo_order


class Test(unittest.TestCase):
    def test_momo(self):
        'orderId=GJX6RPE16&requestId=1640937963817id'
        # print(CheckMomo().get_momo_data('3360854000163609864'))
        # print(check_momo_order('GJX6RPE16', '1640937963817id'))
        print(json.loads(check_payoo_order('3360854000191146243_payoo_1874', '20220419')[1]['ResponseData'])['ResponseCode'])
        self.assertEqual('dummy', 'dummy')


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
