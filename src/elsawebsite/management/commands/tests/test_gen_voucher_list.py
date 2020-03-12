from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from elsawebsite.baseviews import BasePaymentViewVN


class Command(BaseCommand):
    help = 'Test gen voucher list function'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def test_case_wrong_amt():
        """
        Expected log warning ok
        """
        membership, quantity, discount_percent, discount_code, amt, price_reducing_code = \
            'lifetime_membership', 1, 79, 'TELVI', 1995000, ''
        x = BasePaymentViewVN().gen_voucher_list(membership, quantity, discount_percent, discount_code, amt,
                                                 price_reducing_code)
        print(x)
        return x

    def test_case_multi_package(self):
        membership, quantity, discount_percent, discount_code, amt, price_reducing_code = \
            '2 x lifetime_membership and 1 x one_year_credit', 1, 79, 'VNGOOGLE', 2 * 1995000 + 1 * 795000 - 30000, ''
        x = BasePaymentViewVN().gen_voucher_list(membership, quantity, discount_percent, discount_code, amt,
                                                 price_reducing_code)
        print(x)
        return x

    def handle(self, *args, **options):
        """
        Only test on dev or staging
        """
        if settings.ENVIRON == 'PROD':
            print('Please test on staging environment')
            return

        self.test_case_wrong_amt()
        self.test_case_multi_package()
