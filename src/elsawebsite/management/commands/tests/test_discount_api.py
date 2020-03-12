from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
"""
1. Test discount api refactor using discount plan:
Method 1: Client test
Method 2: Command test post function 
"""


class Command(BaseCommand):
    help = 'Test discount api'

    def add_arguments(self, parser):
        parser.add_argument('--voucher', type=str, default='LOUIS_1')
        parser.add_argument('--currency', type=str, default='VND')

    def handle(self, *args, **options):
        from elsawebsite.lead_views import DiscountAPI
        data = {
            'voucher': options.get('voucher', 'LOUIS_1'),
            'discount_code': 'NEWTEST',
            'lead_source': 'NEWPLACE',
            'membership': 'lifetime_membership',
            'price': '1995000',
            'name': 'Hung Vu',
            'email': 'hung.vu@elsanow.io',
            'phone': '0814538798',
            'currency': options.get('currency', 'USD').lower(),
            'crm_id': 'fake_test_000000',
            'type': 'LEAD',
            'method': 'paymo',
        }
        print()
        x = DiscountAPI().handle(data)
        self.stdout.write(f"Result {x.serialize()}", ending='\n')
