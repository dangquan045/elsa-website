import json

from django.core.management.base import BaseCommand
import unittest


# Write your test case here
# from api.views import CheckMomo
from elsawebsite.utils.payment_check import check_momo_order, check_payoo_order, check_shopee_order


class Test(unittest.TestCase):
    def test_momo(self):
        # 'orderId=GJX6RPE16&requestId=1640937963817id'
        # print(CheckMomo().get_momo_data('3360854000163609864'))
        # print(check_momo_order('3360854000289625735_momo_727c', 'MzM2MDg1NDAwMDI4OTYyNTczNV9fb25lX3llYXJfY3JlZGl0X18wODE2MTA5MzQ0X19jdW9uZ3NrdDEzMkBnbWFpbC5jb21fX1ZOVEVMVklfX19fTEVBRF9fTmd1eeG7hW4gTWluaCBDxrDhu51uZ19fR3Jvd3Ro'))
        print(check_payoo_order('3360854000300139347_payoo_23cf', '20230530')[1])
        # print(check_shopee_order('3360854000302545440_shopee_93ed', 615000, 'notqr'))
        # self.assertEqual('dummy', 'dummy')
        # print(check_momo_order('8OYV9STYK'))


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
