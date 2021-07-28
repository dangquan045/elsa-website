from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils.voucher_util import prefix_convert, OXFORD_PACKAGES, OXFORD_PACKAGES_PREFIXES
import unittest
import sys
LIFETIME_MEMBERSHIP = 'lifetime_membership'


class Test(unittest.TestCase):
    def test_starter(self):
        expected_membership = LIFETIME_MEMBERSHIP
        expected_prefix = 'TELVIOXFORD1'
        membership, prefix = prefix_convert('oxford_starter', 'XXX')
        self.assertEqual(membership, expected_membership)
        self.assertEqual(prefix, expected_prefix)

    def test_all(self):
        for _membership in OXFORD_PACKAGES:
            expected_membership = LIFETIME_MEMBERSHIP
            expected_prefix = OXFORD_PACKAGES_PREFIXES[_membership]['MKT']
            membership, prefix = prefix_convert(_membership, 'XXX')
            self.assertEqual(membership, expected_membership)
            self.assertEqual(prefix, expected_prefix)

        for _membership in OXFORD_PACKAGES:
            expected_membership = LIFETIME_MEMBERSHIP
            expected_prefix = OXFORD_PACKAGES_PREFIXES[_membership]['BD']
            membership, prefix = prefix_convert(_membership, 'BDXXX')
            self.assertEqual(membership, expected_membership)
            self.assertEqual(prefix, expected_prefix)


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass

