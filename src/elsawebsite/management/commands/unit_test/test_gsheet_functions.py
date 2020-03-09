from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from elsawebsite.utils.gsheet import post_to_rev_tracking_paypal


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

    def handle(self, *args, **options):
        """
        Only test on dev or staging
        """
        if settings.ENVIRON == 'PROD':
            print('Please test on staging environment')
            return

        self.test_post_to_rev_tracking_paypal()
