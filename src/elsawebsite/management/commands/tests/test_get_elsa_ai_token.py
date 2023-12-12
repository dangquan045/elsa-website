from django.core.management.base import BaseCommand
import unittest
from django.http import HttpResponse, JsonResponse

# Write your test case here
from api.views_proxy import ELSAAIAPI


class Test(unittest.TestCase):
    def test_dummy(self):
        x = ELSAAIAPI().get_token()
        print(x)
        self.assertEqual('dummy', 'dummy')
        x = JsonResponse({'1': 2})
        print(x.getvalue())


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
