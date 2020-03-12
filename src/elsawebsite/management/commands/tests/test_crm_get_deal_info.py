from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from elsawebsite.utils import zoho


class Command(BaseCommand):
    help = 'Test gsheet function'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def test_crm_get_client_info():
        record_id = '3360854000060672193'
        print(zoho.get_client_info(record_id))
        print(zoho.get_deal_from_deal_zoho(record_id))
        print(zoho.get_data_from_deal(record_id))
        print(zoho.get_data_from_deal_v0(record_id))

    def handle(self, *args, **options):
        """
        Only test on dev or staging
        """
        if settings.ENVIRON == 'PROD':
            print('Please test on staging environment')
            return

        self.test_crm_get_client_info()
