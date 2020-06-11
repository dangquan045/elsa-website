import uuid

from django.core.management.base import BaseCommand, CommandError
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
        from elsawebsite.utils.payment_portal import PayPalTweak
        crm_id = str(uuid.uuid4())
        PayPalTweak().create_order_no(crm_id, 'test session')
        x, y = PayPalTweak().get_user_info(f'PAYPAL_{crm_id}')
        self.stdout.write(f"Result {x} {y}", ending='\n')
        assert y == 'test session'
