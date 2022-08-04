from django.core.management.base import BaseCommand
from django.http import HttpRequest

from api.views import PhoneVerificationExternalVoucher
from elsawebsite.lead_views import DiscountMultiAPI


class Command(BaseCommand):
    help = 'check-discount-multi'

    def add_arguments(self, parser):
        pass

    def test_send_code(self):
        data = {
            'voucher': '',
            'currency': 'vnd',
            'discount_code': 'TELVI',
            'lead_source': 'Affiliate',
            'membership': 'one_year_credit',
            'price': 810000,
            'email': 'quyen@elsanow.io',
            'phone': '0934666705',
            'crm_id': '3360854000207335332',
            'name': 'Quyen Test',
            'method': 'payoo',
            'external_provider': 'gotit',
            'external_vouchers[]': '5483113901',
        }
        request = HttpRequest()
        # request._body = json.dumps(data)
        request.POST._mutable = True
        request.POST.update(data)
        print(DiscountMultiAPI().post(request).serialize())

    def test_gen_voucher(self):
        data = {
            'phone': '0934666705',
            'campaign': 'TELVI',
            'signature': 'b2554d499059af9a8af688899a5d5558491e55988c481c236e7b5e9645bf1014',
            'membership': 'one_year_credit',
            'discount_second': '',
            'sms_number': '54355',
        }
        request = HttpRequest()
        request.GET._mutable = True
        request.GET.update(data)
        print(PhoneVerificationExternalVoucher().get(request).serialize())

    def handle(self, *args, **options):
        # self.test_send_code()
        self.test_gen_voucher()
