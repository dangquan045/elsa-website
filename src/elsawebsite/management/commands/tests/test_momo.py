from django.core.management.base import BaseCommand
import unittest


# Write your test case here
from api.views import CheckMomo


class Test(unittest.TestCase):
    def test_momo(self):
        'orderId=GJX6RPE16&requestId=1640937963817id'
        # print(CheckMomo().get_momo_data('3360854000163609864'))
        print(CheckMomo._get_momo_date('GJX6RPE16', '1640937963817id'))
        self.assertEqual('dummy', 'dummy')


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
