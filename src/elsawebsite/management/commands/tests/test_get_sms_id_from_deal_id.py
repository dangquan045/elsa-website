from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from api.views import ZohoCODStageChange


class Command(BaseCommand):
    help = 'Test gsheet function'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def test_get_sms_id_from_deal_id():
        record_id = '3360854000060612009'
        print(ZohoCODStageChange.get_sms_id_from_deal_id(record_id))

    def handle(self, *args, **options):
        """
        Only test on dev or staging
        """
        if settings.ENVIRON == 'PROD':
            print('Please test on staging environment')
            return

        self.test_get_sms_id_from_deal_id()
