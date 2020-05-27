from elsawebsite.utils.redis import mem_cache as EXCHANGE_CRM_MEM
from django.core.management.base import BaseCommand, CommandError
import uuid
import time
from helper import profile as pf


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    @pf.run_async_in_thread
    def test_thread(self):
        time.sleep(10)
        print(f'yyy {EXCHANGE_CRM_MEM.get("xxx")}')  # ok

    @pf.run_async_in_process
    def test_process(self):
        time.sleep(10)
        print(f'zzz {EXCHANGE_CRM_MEM.get("xxx")}')  # ok

    def handle(self, *args, **options):
        self.test_process()
        self.test_thread()
        EXCHANGE_CRM_MEM['xxx'] = '1111'
        print(f'xxx {EXCHANGE_CRM_MEM.get("xxx")}')
