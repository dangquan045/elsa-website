from django.core.management.base import BaseCommand, CommandError

from api.models import FreeVoucher
from elsawebsite.utils import voucher_util
from elsawebsite.utils.voucher_util import get_session_token


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # d = FreeVoucher.query('0369812745')
        # print(d)
        #
        # x = FreeVoucher.get('covid870c60be')
        # print(x.still_effective())
        # print(x.voucher, x.quantity, x.last_modified)
        #
        # x = FreeVoucher.get('covid9a9f8eab')
        # print(x.still_effective())
        # print(x.voucher, x.quantity, x.last_modified)
        # data = {
        #     'phone': '0814538798',
        #     'email': 'hung.vu@elsanow.io',
        #     'name': 'Hung'
        # }
        # try:
        #     FreeVoucher.new(data, verify_by='phone')
        # except Exception as e:
        #     print(str(e))
        #     assert str(e) == 'Invalid: phone is used'
        #
        # data['email'] = 'hung.vuelsanow.io'
        # try:
        #     _ = FreeVoucher.new(data, verify_by='email')
        #     print(_.sms_code)
        # except Exception as e:
        #     print(str(e))
        #     assert str(e) == 'Invalid: email is invalid'
        # x = FreeVoucher.get_email_voucher('hung.vu@elsanow.io')
        # if x:
        #     print(x)
        x = {"name": "Thanks_1_month", "type": "subscription", "value": "one_month_credit", "quantity": 1, "expire_at": "20270801", "number_of_uses": 1, "allow_multiple": False, "prefix": "THANKS1"}
        y = voucher_util.get_voucher(get_session_token(), x)
        print(y)
