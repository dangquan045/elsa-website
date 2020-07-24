import uuid

from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils.payment_portal import PayPalTweak, PayooTweak, MomoTweak

"""
 
"""


class Command(BaseCommand):
    help = 'Test discount api'

    def add_arguments(self, parser):
        parser.add_argument('--voucher', type=str, default='LOUIS_1')
        parser.add_argument('--currency', type=str, default='VND')

    def test_db(self):
        crm_id = str(uuid.uuid4())
        PayPalTweak().create_order_no(crm_id, 'test session')
        x, y = PayPalTweak().get_user_info(f'PAYPAL_{crm_id}')
        self.stdout.write(f"Result {x} {y}", ending='\n')
        assert y == 'test session'

    def test_encode(self):
        session = 'b25lX3llYXJfY3JlZGl0X18wODE0NTM4Nzk4X19odW5nLnZ1QGVsc2Fub3cuaW9fX1JFRlZJX19fX0xFQURfX0h1bmcgVEVTVF9fUkVGRVJSQUxfMTIz'
        _ = PayooTweak.break_info(session)
        print(_)
        try:
            membership, phone, customer_email, discount_code, price_reducing_code, data_type, name = _[:7]
            lead_source = _[7]
        except (ValueError, IndexError):
            print('fail')

    def test_encode_momo(self):
        requestId = 'b25lX3llYXJfY3JlZGl0X18wODE0NTM4Nzk4X19odW5nLnZ1QGVsc2Fub3cuaW9fX1JFRlZJX19fX0xFQURfX0h1bmcgVEVTVF9fUkVGRVJSQUxfMTIz'
        _ = MomoTweak.break_info(requestId)
        print(_)
        try:
            membership, phone, customer_email, discount_code, price_reducing_code, data_type, name = _[:7]
            lead_source = _[7]
        except (ValueError, IndexError):
            print('fail')

    def handle(self, *args, **options):
        self.test_encode_momo()
