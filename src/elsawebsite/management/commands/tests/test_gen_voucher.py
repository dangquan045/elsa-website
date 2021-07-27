from django.core.management.base import BaseCommand
import unittest
from elsawebsite.baseviews import BasePaymentViewVN
from elsawebsite.utils.voucher_util import prefix_convert, OXFORD_PACKAGES, OXFORD_PACKAGES_PREFIXES


# Write your test case here
class Test(unittest.TestCase):
    def test_case_oxford(self):
        oxford = 'oxford_starter'
        membership, quantity, discount_percent, discount_code, amt, price_reducing_code = \
            f'1 x {oxford}', 1, 79, 'TEST', 795000, ''
        x = BasePaymentViewVN().gen_voucher_list(membership, quantity, discount_percent, discount_code, amt,
                                                 price_reducing_code)
        print(x)
        self.assertTrue(x[oxford][0].startswith(OXFORD_PACKAGES_PREFIXES[oxford]['MKT']))

    def test_case_multi_package(self):
        oxford = 'oxford_starter'
        membership, quantity, discount_percent, discount_code, amt, price_reducing_code = \
            f'1 x lifetime_membership and 1 x {oxford}', 1, 79, 'TEST', 2 * 1995000 + 1 * 795000 - 30000, ''
        x = BasePaymentViewVN().gen_voucher_list(membership, quantity, discount_percent, discount_code, amt,
                                                 price_reducing_code)
        print(x)
        self.assertTrue(type(x['lifetime_membership'][0]) == str)
        self.assertTrue(x[oxford][0].startswith(OXFORD_PACKAGES_PREFIXES[oxford]['MKT']))

    def test_case_bogo_discount_first(self):
        bogo = 'TESTBOGO'
        oxford = 'oxford_starter'
        membership, quantity, discount_percent, discount_code, amt, price_reducing_code = \
            f'1 x lifetime_membership', 1, 79, bogo, 2 * 1995000 + 1 * 795000 - 30000, ''
        x = BasePaymentViewVN().gen_voucher_list(membership, quantity, discount_percent, discount_code, amt,
                                                 price_reducing_code)
        print(x)
        self.assertTrue(type(x['lifetime_membership'][0]) == str)
        self.assertTrue(x[oxford][0].startswith(OXFORD_PACKAGES_PREFIXES[oxford]['MKT']))
        pass

    def test_case_bogo_discount_second(self):
        second_discount_code = 'BOGO_OXFORD'
        oxford = 'oxford_starter'
        membership, quantity, discount_percent, discount_code, amt, price_reducing_code = \
            f'1 x lifetime_membership', 1, 79, 'TEST', 1995000, second_discount_code
        x = BasePaymentViewVN().gen_voucher_list(membership, quantity, discount_percent, discount_code, amt,
                                                 price_reducing_code)
        print(x)
        self.assertTrue(type(x['lifetime_membership'][0]) == str)
        self.assertTrue(x[oxford][0].startswith(OXFORD_PACKAGES_PREFIXES[oxford]['MKT']))
        pass


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
