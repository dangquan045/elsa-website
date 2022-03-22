import logging
import time

from django.core.management.base import BaseCommand
import unittest


# Write your test case here
from api.models_cache import HtmlCacheKeys
from elsawebsite.utils import s3
from influencers.models import Influencer


class Test(unittest.TestCase):
    def _clear_cache(self, path):
        keys = HtmlCacheKeys.get_keys(path)
        for key in keys:
            s3.del_cache_key(key)

    def _set_cache(self, path, cache_key, content):
        s3.set_cache_string(cache_key, content, ttl=2*60*60)
        HtmlCacheKeys.save_key(path=path, key=cache_key)

    def test_1(self):
        self._set_cache('path', 'cache_key', 'content')
        time.sleep(1)
        self.assertEqual(s3.get_cache_string('cache_key'), 'content')

    def test_2(self):
        time.sleep(5)
        self._set_cache('path', 'cache_key', 'content 1')
        time.sleep(1)
        self.assertEqual(s3.get_cache_string('cache_key'), 'content 1')

    def test_3(self):
        self._set_cache('path', 'cache_key 1', 'content 1')
        self._set_cache('path', 'cache_key 2', 'content 2')
        time.sleep(10)
        self._clear_cache('path')
        time.sleep(1)
        self.assertTrue(not s3.is_exist('cache_key'))
        self.assertTrue(not s3.is_exist('cache_key 1'))
        self.assertTrue(not s3.is_exist('cache_key 2'))
        self.assertEqual(s3.get_cache_string('cache_key'), None)


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
