from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils import s3
from helper import profile as pf
import time


class Command(BaseCommand):
    help = 'Test dhl'
    email_template_folder = 'emails'

    def add_arguments(self, parser):
        pass

    @pf.run_async_in_thread
    def test_thread(self):
        time.sleep(10)
        # print(f'yyy {s3.currency_ratio()}')  # ok
        print(f'yyy {s3.price()}')  # ok

    @pf.run_async_in_process
    def test_process(self):
        time.sleep(10)
        # print(f'zzz {s3.currency_ratio()}')  # ok
        print(f'zzz {s3.price()}')  # ok

    def handle(self, *args, **options):
        # self.test_process()
        # self.test_thread()
        # s3.update_data()
        s3.update_price_data()
        # print(f'xxx {s3.currency_ratio()}')
        print(f'xxx {s3.price()}')  # ok
