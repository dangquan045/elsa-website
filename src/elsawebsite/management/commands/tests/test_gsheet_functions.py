import json
import time

import requests
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from api.models import Gsheet
from elsawebsite.utils.gsheet import post_to_rev_tracking_paypal, GsheetWriter
from influencers.models import Influencer


class Command(BaseCommand):
    help = 'Test gsheet function'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def test_post_to_rev_tracking_paypal():
        args = ('77556530X4211025X', -20, ['APPEN01CIWFDA'],
                    'fordmarcos@gmail.com', 'APPEN01', 'one_year_credit', 35.99)
        kwargs = {'formatted_date': '2019-12-20', 'device': '!iPhone'}
        post_to_rev_tracking_paypal(*args, **kwargs)

    @staticmethod
    def test_cron_job():
        rows = Gsheet.get_fail_cases()
        for row in rows:
            print(row)
            func = getattr(GsheetWriter, row.function)
            func(*json.loads(row.args), **json.loads(row.kwargs))
            row.flag = True
            row.save()
            try:
                time.sleep(1)
                pass
            except:
                pass

    def handle(self, *args, **options):
        """
        Only test on dev or staging
        """
        if settings.ENVIRON == 'PROD':
            print('Please test on staging environment')
            return

        # self.test_post_to_rev_tracking_paypal()
        # self.test_cron_job()
        # res = requests.get('http://0.0.0.0:5000/api/cron-gsheet')
        # print(res.text)

        influencer = Influencer.objects.filter(discount_code__contains='INFRACHELJAV')[0]
        print(influencer.gsheet_id)

