import logging

from django.core.management.base import BaseCommand
import unittest


# Write your test case here
from influencers.models import Influencer


class Test(unittest.TestCase):
    def _test_influencer(self, discount_code='', lead_source=''):
        try:
            if lead_source:
                influencers = Influencer.objects.filter(discount_code__contains=discount_code,
                                                        lead_source=lead_source)

            else:
                influencers = Influencer.objects.filter(discount_code__contains=discount_code)

            influencer = influencers.get()

            return influencer.gsheet_id
        except Influencer.DoesNotExist:
            logging.warning(f'Influencer not exist with discount_code {discount_code}')
            return 0
        except Influencer.MultipleObjectsReturned:

            logging.warning(f'Found multiple Infs with discount_code {discount_code} and lead_source {lead_source}')

            gsheet_id = '1Hg48VC31w3MgpCX4AOICcAoOE8AHwkBr3y5HN9l7vJM'

            return gsheet_id
        except IndexError:
            return -1

    def test_1(self):
        print('Test dummy: No inf')
        self.assertEqual(self._test_influencer('dummy', 'dummy'), 0)

    def test_2(self):
        print('Test exist 1, no lead source')
        self.assertEqual(self._test_influencer('WINTEREN', ''), '1AlYd95NCgVRQw3PHDzE3ixmdJsm8AJWA_qp2IZCQt-o')

    def test_3(self):
        print('Test exist 1, with lead source')
        self.assertEqual(self._test_influencer('WINTEREN', 'WINTER'), '1AlYd95NCgVRQw3PHDzE3ixmdJsm8AJWA_qp2IZCQt-o')

    def test_4(self):
        print('Test exist 2, no lead source')
        self.assertEqual(self._test_influencer('INFVN', ''), '1Hg48VC31w3MgpCX4AOICcAoOE8AHwkBr3y5HN9l7vJM')

    def test_5(self):
        print('Test exist 2, with lead source')
        self.assertEqual(self._test_influencer('INFVN', 'Affiliate_ADPIA'), '1Hg48VC31w3MgpCX4AOICcAoOE8AHwkBr3y5HN9l7vJM')


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
