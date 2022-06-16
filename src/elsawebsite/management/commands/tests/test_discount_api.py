from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from discount.models import UniqueDiscountCode
from elsawebsite.baseviews import MultiMembership
from elsawebsite.discount_plan import DiscountSecond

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

    def test_discount_unique(self):
        x = 'HOLE1Y-8f5418c1'
        code = DiscountSecond(x)
        assert code
        print(code.price('BD', 'vnd', 'one_year_credit'))
        assert code.code.can_apply('payoo')
        try:
            assert not code.code.can_apply('paypal')
        except Exception as e:
            assert str(e) == 'The discount code HOLE1Y not work for the method paypal'

    def test_discount_unique_used(self):
        x = 'HOLE1Y-8f5418c1'
        code = DiscountSecond(x)
        code.mark_unique_code_used(membership='one_year_credit',
                              method='test', price=99.99, prefix='Test', lead_source='')
        assert code
        print(code.price('BD', 'vnd', 'one_year_credit'))
        assert code.code.can_apply('payoo')
        try:
            assert not code.code.can_apply('paypal')
        except Exception as e:
            assert str(e) == 'The discount code HOLE1Y not work for the method paypal'

    def test_discount_unique_using(self):
        x = 'HOLE1Y-76d5d547'
        code = DiscountSecond(x)
        print(code.code)
        assert not code.code

    def test_api_1(self, *args, **options):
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

    def test_api_2(self, *args, **options):
        from elsawebsite.lead_views import DiscountAPI
        data = {
            'voucher': options.get('voucher', 'HOLE1Y-8f5418c1'),
            'discount_code': 'BD',
            'lead_source': 'LP2',
            'membership': 'one_year_credit',
            'price': '692000',
            'name': 'Hung Vu',
            'email': 'hung.vu@elsanow.io',
            'phone': '0814538798',
            'currency': options.get('currency', 'vnd').lower(),
            'crm_id': 'fake_test_000000',
            'type': 'LEAD',
            'method': 'payoo',
        }
        print()
        x = DiscountAPI().handle(data)
        self.stdout.write(f"Result {x.serialize()}", ending='\n')

    def test_using(self):
        x = 'HOLE1Y-8f5418c1'
        assert DiscountSecond(x).code
        assert DiscountSecond(x).code
        assert DiscountSecond(x).code
        assert not DiscountSecond(x).code

    def test_discount(self):
        x = 'BOGO_OXFORD'
        print(DiscountSecond(x).price('TELVI', 'vnd', 'one_year_credit'))

    def test_api_shopee(self, *args, **options):
        from elsawebsite.lead_views import ShopeeCode
        data = {
            'voucher': 'OP30',
            'discount_code': 'VNAFF',
            'lead_source': 'LP2',
            'membership': 'one_year_credit',
            'price': '805000',
            'name': 'Hung Vu',
            'email': 'hung.vu@elsanow.io',
            'phone': '0814538798',
            'currency': options.get('currency', 'vnd').lower(),
            'crm_id': 'fake_test_000000',
            'type': 'LEAD',
            'method': 'shopee',
        }
        print()
        x = ShopeeCode().handle(data)
        self.stdout.write(f"Result {x}", ending='\n')
    def test_price_gsheet(self):
        data = {
            'voucher': 'OP30',
            'discount_code': 'VNAFF',
            'lead_source': 'LP2',
            'membership': 'one_year_credit',
            'price': '805000',
            'name': 'Hung Vu',
            'email': 'hung.vu@elsanow.io',
            'phone': '0814538798',
            'currency': 'vnd',
            'crm_id': 'fake_test_000000',
            'type': 'LEAD',
            'method': 'shopee',
        }
        multi_membership = MultiMembership()
        package_dict = multi_membership.get_package_dict(membership=data['membership'],
                                                         discount_code=data['discount_code'],
                                                         currency=data['currency'],
                                                         price_reducing_code=data['voucher'],
                                                         voucher_dict={data['membership']: ["VNAFFMQ3TAYZRMU4Q (Khóa học nói tiếng Anh ELSA 1 năm)"]})
        print(package_dict)

    def handle(self, *args, **options):
        # self.test_discount_unique()
        # self.test_discount_unique_used()
        # self.test_discount_unique_using()
        # UniqueDiscountCode.clean_using_ten_mins()
        # UniqueDiscountCode.mark_used('8f5418c1')
        # self.test_api_2()
        # self.test_using()
        self.test_price_gsheet()